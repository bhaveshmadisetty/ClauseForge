"""Harbor task packaging + the Harbor nop/oracle gate."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from .core import EVIDENCE, ROOT, TASKS, TEMPLATES, read_json, run, write, write_json

TASK_TOML = '''schema_version = "1.4"

# The agent edits only the library source; this dir is copied into a FRESH verifier sandbox,
# so the agent cannot tamper with tests or the grader.
artifacts = {artifacts}

[task]
name = "clauseforge/{repo}-{slug}"
description = {summary}
authors = [{{ name = "ClauseForge (Team Last of Us)" }}]
keywords = {keywords}

[metadata]
repository_url = "{repository_url}"
base_ref = "{base_ref}"
base_commit = "{base_commit}"
base_commit_hash = "{base_commit}"
license = "{license}"
category = "feature"
difficulty = "{difficulty}"
taxonomy_cell = "{cell_id}"
behaviour_dimension = {dimension}
clauses = {n_clauses}
fail_to_pass_tests = {n_f2p}
pass_to_pass_tests = {n_p2p}
near_miss_mutants_killed = "{mutants_killed}"
generator = "clauseforge {version} / {models}"
{amend_line}
[verifier]
timeout_sec = 900.0
environment_mode = "separate"

[agent]
timeout_sec = 3600.0

[environment]
build_timeout_sec = 1800.0
cpus = 2
memory_mb = 4096
storage_mb = 10240
'''

VERSION = "0.1.0"


def package(adapter: dict, cell: dict, wt: Path, patch: str, test_file: str,
            verdict: dict, meta: dict, models: list[str], amendments: int = 0) -> Path:
    slug = meta["slug"]
    d = TASKS / slug
    if d.exists():
        shutil.rmtree(d)
    write(d / "instruction.md", (wt / "_task" / "instruction.md").read_text(encoding="utf-8"))
    write(d / "environment" / "Dockerfile",
          adapter["dockerfile_template"].replace("{{BASE_COMMIT}}", adapter["base_commit"]))
    write(d / "solution" / "solution.patch", patch)
    shutil.copy(TEMPLATES / "solve.sh", d / "solution" / "solve.sh")
    write(d / "tests" / test_file, (wt / "_task" / test_file).read_text(encoding="utf-8"))
    write(d / "tests" / "test.sh", (TEMPLATES / "test.sh").read_text().replace("{{TEST_FILE}}", test_file))
    for name in ("grade.py", "tf_results.py"):
        shutil.copy(TEMPLATES / name, d / "tests" / name)
    write_json(d / "tests" / "fail_to_pass.json", verdict["fail_to_pass"])
    write_json(d / "tests" / "pass_to_pass.json", verdict["pass_to_pass"])
    k = verdict["mutants"]
    write(d / "task.toml", TASK_TOML.format(
        artifacts=json.dumps(adapter["artifacts"]), repo=adapter["name"], slug=slug,
        summary=json.dumps(meta.get("summary", meta.get("title", slug))),
        keywords=json.dumps([adapter["language"], adapter["name"], "feature", cell["id"]]),
        repository_url=adapter["repository_url"], base_ref=adapter["base_ref"],
        base_commit=adapter["base_commit"], license=adapter["license"],
        difficulty=cell.get("difficulty", "medium"), cell_id=cell["id"],
        dimension=json.dumps(cell["dimension"]), n_clauses=len(meta.get("clauses", [])),
        n_f2p=len(verdict["fail_to_pass"]), n_p2p=len(verdict["pass_to_pass"]),
        mutants_killed=f"{sum(v == 'killed' for v in k.values())}/{len(k)}",
        version=VERSION, models=",".join(models) or "claude-code",
        amend_line=f"post_batch_amendments = {amendments}\n" if amendments else ""))
    return d


def harbor_gate(task_dir: Path, agents=("nop", "oracle"), label: str = "") -> dict:
    """Run the task through Harbor itself. Expected: nop -> 0.0, oracle -> 1.0."""
    harbor = str(ROOT / ".venv" / "Scripts" / "harbor.exe")
    if not Path(harbor).exists():
        harbor = shutil.which("harbor") or "harbor"
    out = {}
    for agent in agents:
        infra_errors = []
        for attempt in range(3):   # null reward = environment crash (infra), not a task verdict -> retry
            jobs = ROOT / "jobs" / task_dir.name / (label + agent)
            shutil.rmtree(jobs, ignore_errors=True)
            t0 = time.time()
            p = run([harbor, "run", "-p", str(task_dir), "-a", agent, "-k", "1", "-o", str(jobs), "-y"],
                    timeout=3600)
            rewards = [float(f.read_text().strip() or "nan") for f in jobs.rglob("verifier/reward.txt")]
            details = [read_json(f) for f in jobs.rglob("verifier/details.json")]
            out[agent] = {"reward": rewards[0] if rewards else None, "exit": p.returncode,
                          "seconds": round(time.time() - t0), "details": details[0] if details else None,
                          "infra_retries": infra_errors}
            if rewards:
                break
            infra_errors.append((p.stdout + p.stderr)[-600:])
            out[agent]["stdout_tail"] = (p.stdout + p.stderr)[-1500:]
    out["passed"] = out.get("nop", {}).get("reward") == 0.0 and out.get("oracle", {}).get("reward") == 1.0
    write_json(EVIDENCE / task_dir.name / f"{label}harbor_gate.json", out)
    return out
