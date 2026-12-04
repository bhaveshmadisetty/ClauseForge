"""Gate self-test: corrupt known-good tasks on purpose and check the right gate rejects each one.

This tests the validator itself: a gate that never fires proves nothing.
"""
from __future__ import annotations

import re

from .core import EVIDENCE, TASKS, log_event, read_json, run, write_json
from .validate import evaluate, run_container
from .workspace import fresh_worktree, source_diff


def _hollow_tests(src: str) -> str:
    """Every test body becomes `assert True`: tests that cannot detect anything."""
    return re.sub(r"(^def test_\w+\([^)]*\):\n)((?:[ \t]+.*\n|[ \t]*\n)+)", r"\1    assert True\n\n", src, flags=re.M)


def _keep_one_test(src: str) -> str:
    """Keep only the first test function: most clauses left untested."""
    parts = re.split(r"(?=^def test_)", src, flags=re.M)
    return "".join(parts[:2])


def _regression_patch(adapter: dict, patch: str) -> str:
    """Reference + a subtle change to existing behaviour (help text of every command)."""
    wt = fresh_worktree(adapter, "_selftest")
    (wt / "_p.patch").write_text(patch, encoding="utf-8", newline="\n")
    run(["git", "apply", "--whitespace=nowarn", "_p.patch"], cwd=wt, check=True)
    f = wt / "src" / "click" / "formatting.py"
    s = f.read_text(encoding="utf-8")
    s = s.replace("prefix = f\"{_('Usage:')} \"", "prefix = f\"{_('usage:')} \"", 1)
    assert "_('usage:')" in s, "corruption target not found"
    f.write_text(s, encoding="utf-8", newline="\n")
    return source_diff(wt, adapter)


def selftest(adapter: dict, limit: int = 3) -> dict:
    tasks = sorted(d for d in TASKS.iterdir() if (d / "task.toml").exists())[:limit]
    cases = []
    for t in tasks:
        test_file = next(p.name for p in (t / "tests").glob("test_feature_*.py"))
        tests = (t / "tests" / test_file).read_text(encoding="utf-8")
        patch = (t / "solution" / "solution.patch").read_text(encoding="utf-8")
        instruction = (t / "instruction.md").read_text(encoding="utf-8")
        rec = read_json(EVIDENCE / t.name / "validation.json", {})
        meta = {"clauses": rec.get("clauses", [])}
        attempts = sorted((EVIDENCE / "_cells" / rec.get("evidence_key", rec.get("cell", "?"))).glob("attempt*"),
                          key=lambda d: int(d.name.removeprefix("attempt")))
        mutants = {p.stem: p.read_text(encoding="utf-8")
                   for p in (attempts[-1] / "mutants").glob("*.patch")
                   if not p.stem.startswith("CX_")} if attempts else {}
        first_mutant = next(iter(mutants.values()), None)

        corruptions = [
            ("hollow tests (every body = assert True)", "G4_feature_tests_fail_on_base", tests, _hollow_tests(tests), patch, instruction, mutants),
            ("weak suite (only first test kept)", "G6_near_miss_mutants_killed", tests, _keep_one_test(tests), patch, instruction, mutants),
            ("wrong reference (a near-miss mutant shipped as the solution)", "G2_reference_passes_feature_tests_x3", tests, tests, first_mutant, instruction, {}),
            ("reference silently changes existing behaviour", "G3_no_regressions", tests, tests, _regression_patch(adapter, patch), instruction, {}),
            ("solution diff pasted into instruction", "G7_no_solution_leak", tests, tests, patch, instruction + "\n```diff\n" + patch + "\n```\n", mutants),
            ("clause R1 deleted from instruction", "G5b_clauses_stated_in_instruction", tests, tests, patch,
             re.sub(r"^\s*\**R1\b.*$", "", instruction, count=1, flags=re.M), mutants),
        ]
        for name, gate, _orig, c_tests, c_patch, c_instr, c_mut in corruptions:
            if not c_patch:
                continue
            vdir = EVIDENCE / "_selftest" / t.name / gate
            run_container(adapter, vdir, test_file, c_tests, c_patch, c_mut)
            v = evaluate(vdir, test_file, meta, c_instr, c_patch, [])
            caught = (not v["accepted"]) and (v["gates"].get(gate) is False)
            cases.append({"task": t.name, "corruption": name, "expected_gate": gate, "caught": caught,
                          "rejected": not v["accepted"],
                          "failed_gates": [g for g, ok in v["gates"].items() if not ok]})
            log_event("selftest", task=t.name, corruption=name, caught=caught)
    out = {"cases": cases, "caught": sum(c["caught"] for c in cases), "total": len(cases)}
    write_json(EVIDENCE / "gate_selftest.json", out)
    return out
