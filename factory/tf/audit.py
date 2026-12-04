"""Independent behaviour audit: predictions written from instruction.md alone, then run against the reference.

For each shipped task a fresh Claude Code session (separate from the generator, never shown the reference,
the tests or the mutants) reads only the instruction plus the repository at the base commit and writes
probe tests: ordinary cases and tricky interactions it predicts the instruction decides. The probe file is
hashed and logged BEFORE anything executes, so the predictions provably precede the result. The probes then
run in Docker against the unmodified repo and against the shipped reference.

A probe the reference fails is a disagreement. Each one is triaged (reference bug -> `tf amend`; ambiguous
wording -> clarify via `tf amend`; wrong prediction -> recorded as such) in `findings/audit_dispositions.json`.
The auditor is the same model family as the generator, so it can share the generator's blind spots; it is an
independent session, not an independent mind.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .core import EVIDENCE, PROMPTS, ROOT, TASKS, TEMPLATES, log_event, read_json, run, write, write_json
from .llm import claude
from .validate import ensure_image
from .workspace import fresh_worktree

DISPOSITIONS = ROOT / "findings" / "audit_dispositions.json"
LEAK_MARKERS = ("solution.patch", "fail_to_pass", "pass_to_pass", "mutants.json", "test_feature_",
                "blind_solution", "evidence", "/tasks/", "\\tasks\\", "_task/")


def _probe_file(slug: str) -> str:
    return f"test_audit_{slug.replace('-', '_')}.py"


def _parse_probes(src: str) -> tuple[list[dict], list[str]]:
    probes = []
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [], [f"probe file does not parse: {e}"]
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            m = re.match(r"test_(r\d+)_(ordinary|tricky)_", node.name)
            probes.append({"name": node.name, "clause": m[1].upper() if m else "?",
                           "kind": m[2] if m else "?", "prediction": (ast.get_docstring(node) or "").strip()})
    ambiguities = [b.strip() for b in re.findall(r"^# AMBIGUITY:(.*(?:\n#(?! AMBIGUITY:).*)*)", src, re.M)]
    return probes, ambiguities


def _session_leaks(session_id: str | None, wt: Path) -> list[str]:
    """Paths the auditor's session touched that hint at the answer (tasks/, evidence/, reference, tests)."""
    if not session_id:
        return ["(no session id)"]
    logs = list((Path.home() / ".claude" / "projects").glob(f"*/{session_id}.jsonl"))
    hits = []
    for log in logs:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                msg = json.loads(line).get("message", {})
            except json.JSONDecodeError:
                continue
            for part in msg.get("content", []) if isinstance(msg.get("content"), list) else []:
                if part.get("type") != "tool_use":
                    continue
                arg = json.dumps(part.get("input", {}))
                if any(k in arg for k in LEAK_MARKERS) and "_audit" not in arg:
                    hits.append(arg[:200])
    return hits if logs else ["(session log not found)"]


def audit_one(adapter: dict, task: Path) -> dict:
    slug = task.name
    pf = _probe_file(slug)
    out_dir = EVIDENCE / slug / "audit"
    shutil.rmtree(out_dir, ignore_errors=True)
    wt = fresh_worktree(adapter, f"audit-{slug}")
    instruction = (task / "instruction.md").read_text(encoding="utf-8")
    r = claude((PROMPTS / "audit.md").read_text(encoding="utf-8").format(
        repo=adapter["name"], instruction=instruction, test_file=pf), cwd=wt)
    src_path = wt / "_audit" / pf
    if not src_path.exists():
        res = {"task": slug, "error": "auditor wrote no probe file", "session_id": r["session_id"]}
        write_json(out_dir / "audit.json", res)
        return res
    src = src_path.read_text(encoding="utf-8")
    sha = hashlib.sha256(src.encode()).hexdigest()
    write(out_dir / pf, src)
    # the predictions are frozen and logged before any code runs
    log_event("audit_predictions_recorded", task=slug, sha256=sha, session_id=r["session_id"])
    recorded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    probes, ambiguities = _parse_probes(src)
    vdir = out_dir / "run"
    write(vdir / "solution.patch", (task / "solution" / "solution.patch").read_text(encoding="utf-8"))
    write(vdir / pf, src)
    shutil.copy(TEMPLATES / "tf_results.py", vdir / "tf_results.py")
    shutil.copy(TEMPLATES / "audit_in_container.sh", vdir / "audit_in_container.sh")
    ensure_image(adapter)
    p = run(["docker", "run", "--rm", "--network", "none", "-v", f"{vdir.resolve()}:/w",
             adapter["image_tag"], "bash", "/w/audit_in_container.sh", pf], timeout=900)
    write(vdir / "out" / "container.log", p.stdout + p.stderr)
    base = read_json(vdir / "out" / "base.json", {}) or {}
    ref = read_json(vdir / "out" / "ref.json", {}) or {}
    for pr in probes:
        node = f"tests/{pf}::{pr['name']}"
        pr["reference"] = ref.get(node, "not run")
        pr["base"] = base.get(node, "not run")
    res = {"task": slug, "probe_file": f"evidence/{slug}/audit/{pf}", "sha256": sha, "recorded_at": recorded_at,
           "session_id": r["session_id"], "models": r["models"], "est_cost_usd": r["cost_usd"],
           "probes": probes, "ambiguities": ambiguities,
           "agree": sum(p_["reference"] == "passed" for p_ in probes),
           "disagree": [p_["name"] for p_ in probes if p_["reference"] != "passed"],
           "session_paths_outside_worktree": _session_leaks(r["session_id"], wt)}
    write_json(out_dir / "audit.json", res)
    log_event("audit", task=slug, probes=len(probes), agree=res["agree"], disagree=len(res["disagree"]),
              ambiguities=len(ambiguities))
    return res


def calibrate(adapter: dict) -> list[dict]:
    """Run each task's audit probes against its known-wrong previous reference (from `tf amend`).
    Shows whether the audit would flag a defect we already know about. Caveat: the probes were written from the
    AMENDED instruction, which states the fixed case, so this is easier than finding the defect cold."""
    out = []
    for rec_path in sorted((EVIDENCE / "_cells").glob("*/record.json")):
        rec = read_json(rec_path, {})
        for am in rec.get("amendments", []):
            slug, old = rec.get("slug"), ROOT / am["previous_reference"]
            res = read_json(EVIDENCE / slug / "audit" / "audit.json", {})
            if not res.get("probes") or not old.exists():
                continue
            pf = _probe_file(slug)
            vdir = EVIDENCE / slug / "audit" / f"calibration_amend{am['amendment']}"
            shutil.rmtree(vdir, ignore_errors=True)
            write(vdir / "solution.patch", old.read_text(encoding="utf-8"))
            shutil.copy(EVIDENCE / slug / "audit" / pf, vdir / pf)
            shutil.copy(TEMPLATES / "tf_results.py", vdir / "tf_results.py")
            shutil.copy(TEMPLATES / "audit_in_container.sh", vdir / "audit_in_container.sh")
            p = run(["docker", "run", "--rm", "--network", "none", "-v", f"{vdir.resolve()}:/w",
                     adapter["image_tag"], "bash", "/w/audit_in_container.sh", pf], timeout=900)
            write(vdir / "out" / "container.log", p.stdout + p.stderr)
            ref = read_json(vdir / "out" / "ref.json", {}) or {}
            failing = [pr["name"] for pr in res["probes"] if ref.get(f"tests/{pf}::{pr['name']}") != "passed"]
            out.append({"task": slug, "amendment": am["amendment"], "probes": len(res["probes"]),
                        "probes_failing_old_reference": failing, "flagged": bool(failing)})
            log_event("audit_calibration", task=slug, flagged=bool(failing), failing=len(failing))
    write_json(EVIDENCE / "audit_calibration.json", out)
    return out


def audit(adapter: dict, jobs: int = 3, only: list[str] | None = None) -> dict:
    tasks = sorted(d for d in TASKS.iterdir() if (d / "task.toml").exists() and (not only or d.name in only))

    def safe(t):
        try:
            return audit_one(adapter, t)
        except Exception as e:  # one failure must not kill the batch
            log_event("audit_error", task=t.name, error=str(e)[:300])
            return {"task": t.name, "error": str(e)[:300]}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(safe, tasks))
    return summarise()


def summarise() -> dict:
    disp = read_json(DISPOSITIONS, {}) or {}
    rows = [read_json(d / "audit" / "audit.json") for d in sorted(EVIDENCE.iterdir()) if (d / "audit" / "audit.json").exists()]
    rows = [r for r in rows if r]
    for r in rows:
        for p in r.get("probes", []):
            p["disposition"] = disp.get(f"{r['task']}::{p['name']}", "agrees" if p.get("reference") == "passed" else "untriaged")
    out = {"tasks": len(rows), "probes": sum(len(r.get("probes", [])) for r in rows),
           "agree": sum(r.get("agree", 0) for r in rows),
           "disagree": sum(len(r.get("disagree", [])) for r in rows),
           "ambiguities": sum(len(r.get("ambiguities", [])) for r in rows), "results": rows}
    write_json(EVIDENCE / "audit.json", out)
    return out
