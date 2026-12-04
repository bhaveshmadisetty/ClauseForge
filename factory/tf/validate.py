"""Docker-based validation gates. Every verdict here comes from executing code, not from an LLM."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from .core import TEMPLATES, WORK, read_json, run, write

REPEATS = 3                      # reference must pass feature tests 3/3 times (flakiness)
MIN_MUTANT_KILL = 1.0            # every near-miss implementation must be caught
MAX_LEAK = 0.25                  # max share of substantive patch lines quoted verbatim in instruction
COUNTEREXAMPLE = "CX_"           # mutant-id prefix for externally reported wrong implementations (G9)


def ensure_image(adapter: dict) -> None:
    tag = adapter["image_tag"]
    if run(["docker", "image", "inspect", tag]).returncode == 0:
        return
    ctx = WORK / "_image"
    write(ctx / "Dockerfile", adapter["dockerfile_template"].replace("{{BASE_COMMIT}}", adapter["base_commit"]))
    run(["docker", "build", "-q", "-t", tag, str(ctx)], timeout=1800, check=True)


def run_container(adapter: dict, vdir: Path, test_file: str, test_src: str, patch: str,
                  mutants: dict[str, str], cross: dict[str, str] | None = None) -> None:
    if vdir.exists():
        shutil.rmtree(vdir)
    write(vdir / "solution.patch", patch)
    write(vdir / test_file, test_src)
    for mid, p in mutants.items():
        write(vdir / "mutants" / f"{mid}.patch", p)
    for xid, p in (cross or {}).items():
        write(vdir / "cross" / f"{xid}.patch", p)
    for name in ("tf_results.py", "validate_in_container.sh"):
        shutil.copy(TEMPLATES / name, vdir / name)
    ensure_image(adapter)
    args = [test_file, str(REPEATS)] + (["/w/cross"] if cross else [])
    p = run(["docker", "run", "--rm", "--network", "none", "-v", f"{vdir.resolve()}:/w",
             adapter["image_tag"], "bash", "/w/validate_in_container.sh", *args], timeout=1800)
    write(vdir / "out" / "container.log", p.stdout + p.stderr)


def _ids(results: dict | None, prefix: str) -> list[str]:
    return sorted(k for k in (results or {}) if k.startswith(prefix))


def evaluate(vdir: Path, test_file: str, meta: dict, instruction: str, patch: str,
             mutant_problems: list[str]) -> dict:
    """Turn raw container results into gate verdicts + actionable findings for the repair loop."""
    out = vdir / "out"
    prefix = f"tests/{test_file}::"
    base_f = read_json(out / "base_feature.json", {})
    base_full = read_json(out / "base_full.json", {})
    ref_full = read_json(out / "ref_full.json")
    gates, findings = {}, []

    # G1 reference patch applies at base commit
    gates["G1_patch_applies"] = ref_full is not None
    if not gates["G1_patch_applies"]:
        findings.append("Reference patch does not apply: " + (out / "apply.err").read_text()[:800])
        return {"gates": gates, "findings": findings, "accepted": False}

    feature_ids = _ids(ref_full, prefix)
    collect_err = [k for k, v in ref_full.items() if k.startswith(f"tests/{test_file}") and v == "error"]
    gates["G0_tests_collected"] = len(feature_ids) >= 4 and not collect_err
    if not gates["G0_tests_collected"]:
        findings.append(f"Feature test file collected {len(feature_ids)} tests; errors: {collect_err[:5]}")

    # G2 reference passes every feature test, REPEATS times
    runs = [ref_full] + [read_json(out / f"ref_feature_{i}.json", {}) for i in range(2, REPEATS + 1)]
    ref_fail = sorted({t for r in runs for t in feature_ids if r.get(t) != "passed"})
    gates["G2_reference_passes_feature_tests_x%d" % REPEATS] = not ref_fail and bool(feature_ids)
    if ref_fail:
        findings.append(f"Feature tests failing WITH the reference implementation: {ref_fail}")

    # G3 regression: everything that passed at base still passes with the reference
    p2p = sorted(k for k, v in base_full.items() if v == "passed")
    regress = [t for t in p2p if ref_full.get(t) != "passed"]
    gates["G3_no_regressions"] = bool(p2p) and not regress
    if regress:
        findings.append(f"Existing tests broken by the reference implementation: {regress[:20]}")

    # G4 feature tests fail on the unmodified repo (tests that pass at base are pruned, not kept)
    base_pass = [t for t in feature_ids if base_f.get(t) == "passed"]
    f2p = [t for t in feature_ids if t not in base_pass and t not in ref_fail]
    gates["G4_feature_tests_fail_on_base"] = len(base_pass) <= max(1, len(feature_ids) // 5) and len(f2p) >= 4
    if base_pass:
        findings.append(f"These feature tests already PASS on the unmodified repo (they test nothing new): {base_pass}")

    # G5 clause traceability: every requirement clause has >=1 fail-to-pass test
    clause_ids = [c["id"] for c in meta.get("clauses", [])]
    stated = set(re.findall(r"^\s*\**R(\d+)\b", instruction, re.M))
    uncovered = [c for c in clause_ids
                 if not any(t.split("::")[1].lower().startswith(f"test_{c.lower()}_") for t in f2p)]
    gates["G5_every_clause_tested"] = bool(clause_ids) and not uncovered
    gates["G5b_clauses_stated_in_instruction"] = {c.lstrip("R") for c in clause_ids} <= stated
    if uncovered:
        findings.append(f"Clauses without any fail-to-pass test: {uncovered}")
    if not gates["G5b_clauses_stated_in_instruction"]:
        findings.append("meta.json clauses do not all appear as numbered R<k>. clauses in instruction.md")

    # G6 near-miss mutants: each must make >=1 F2P test fail
    mutants, counter = {}, {}
    for p in sorted((vdir / "mutants").glob("*.patch")):
        mid = p.stem
        res = read_json(out / f"mut_{mid}.json")
        if res is None:
            v = "did_not_apply"
        else:
            v = "killed" if any(res.get(t) != "passed" for t in f2p) else "survived"
        (counter if mid.startswith(COUNTEREXAMPLE) else mutants)[mid] = v
    killed = sum(v == "killed" for v in mutants.values())
    kill_rate = killed / len(mutants) if mutants else 0.0
    covered_clauses = {m.split("_")[0] for m in mutants}
    gates["G6_near_miss_mutants_killed"] = (kill_rate >= MIN_MUTANT_KILL and not mutant_problems
                                            and set(clause_ids) <= covered_clauses)
    survived = [m for m, v in mutants.items() if v != "killed"]
    if survived:
        findings.append(f"Near-miss mutants NOT detected by the tests (tests too weak or mutant equivalent): {survived}")
    findings += mutant_problems
    if not set(clause_ids) <= covered_clauses:
        findings.append(f"Clauses without a mutant: {sorted(set(clause_ids) - covered_clauses)}")

    # G9 counterexamples: an implementation someone outside the factory showed to be wrong (e.g. the
    # previous reference, after a reviewer found an input it mishandles) must now fail >=1 F2P test
    if counter:
        escaped = [m for m, v in counter.items() if v != "killed"]
        gates["G9_counterexamples_rejected"] = not escaped
        if escaped:
            findings.append(f"Reported counterexample implementations still pass every feature test: {escaped}. "
                            "Add a test (under the clause it violates) that fails for that implementation.")

    # G7 leakage: instruction must not quote the solution
    added = [l[1:].strip() for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
    substantive = [l for l in added if len(l) >= 25 and not l.startswith(("#", '"""', "'''"))]
    leaked = [l for l in substantive if l in instruction]
    leak = len(leaked) / len(substantive) if substantive else 0.0
    gates["G7_no_solution_leak"] = leak <= MAX_LEAK
    if leak > MAX_LEAK:
        findings.append(f"instruction.md quotes {leak:.0%} of the solution's code lines verbatim; describe behaviour instead")

    accepted = all(gates.values())
    return {
        "gates": gates, "findings": findings, "accepted": accepted,
        "fail_to_pass": f2p, "pass_to_pass": p2p, "pruned_base_passing": base_pass,
        "mutants": mutants, "mutant_kill_rate": round(kill_rate, 3), "counterexamples": counter,
        "leak_ratio": round(leak, 3),
        "stats": {"feature_tests": len(feature_ids), "f2p": len(f2p), "p2p": len(p2p),
                  "clauses": len(clause_ids), "patch_added_lines": len(added)},
    }


def log_excerpts(vdir: Path, verdict: dict, limit: int = 6000) -> str:
    out, chunks = vdir / "out", []
    names = ["ref_full"] if not verdict["gates"].get("G2_reference_passes_feature_tests_x%d" % REPEATS, True) \
        or not verdict["gates"].get("G3_no_regressions", True) else []
    names += [f"mut_{m}" for m, v in verdict.get("mutants", {}).items() if v == "survived"][:3]
    names += [f"mut_{m}" for m, v in verdict.get("counterexamples", {}).items() if v != "killed"][:2]
    for n in names:
        f = out / f"{n}.log"
        if f.exists():
            text = f.read_text(errors="replace")
            chunks.append(f"### {n}.log (tail)\n{text[-2500:]}")
    return "\n\n".join(chunks)[-limit:] or "(no logs)"
