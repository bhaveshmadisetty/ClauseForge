"""Blind-solve gate: an independent Claude session implements each task from instruction.md ALONE
(fresh checkout at base_commit, never sees the tests, reference or mutants). Its patch is graded by
Harbor's own verifier (the task copy's solution.patch is swapped for the blind patch and run with the
`oracle` agent, which only applies the patch).

High rewards show the instruction is sufficient and tests are not over-specified; low rewards flag
under-specified or genuinely hard tasks (inspect the failing tests to tell which).
Uses the logged-in Claude Code CLI only (subscription); no API key is used.
"""
from __future__ import annotations

import shutil
from concurrent.futures import ThreadPoolExecutor

from .core import EVIDENCE, TASKS, WORK, log_event, read_json, write, write_json
from .llm import claude
from .package import harbor_gate
from .workspace import fresh_worktree, source_diff

PROMPT = """You are working in a checkout of the `{repo}` Python library. Implement the feature request
below by editing the library source under {source_dirs}. Match the existing code style.
You cannot run code in this environment, so read the relevant source carefully.
Do not modify or add tests. When done, reply with one line summarising the change.

=== FEATURE REQUEST ===
{instruction}
"""


def blind_one(adapter: dict, task) -> dict:
    slug = task.name
    wt = fresh_worktree(adapter, f"blind-{slug}")
    instruction = (task / "instruction.md").read_text(encoding="utf-8")
    r = claude(PROMPT.format(repo=adapter["name"], source_dirs=", ".join(adapter["source_dirs"]),
                             instruction=instruction), cwd=wt)
    patch = source_diff(wt, adapter)
    trial = WORK / "blind" / slug
    shutil.rmtree(trial, ignore_errors=True)
    shutil.copytree(task, trial)
    write(trial / "solution" / "solution.patch", patch)
    hg = harbor_gate(trial, agents=("oracle",), label="blind_") if patch.strip() else {"oracle": {"reward": 0.0, "details": None}}
    det = hg["oracle"].get("details") or {}
    out = {"task": slug, "reward": hg["oracle"]["reward"], "patch_lines": patch.count("\n"),
           "f2p_passed": det.get("f2p_passed"), "f2p_total": det.get("f2p_total"),
           "p2p_failed_count": det.get("p2p_failed_count"), "f2p_failed": det.get("f2p_failed", []),
           "turns": r["turns"], "llm_is_error": r["is_error"], "est_cost_usd": r["cost_usd"]}
    write(EVIDENCE / slug / "blind_solution.patch", patch)
    write_json(EVIDENCE / slug / "blind_solve.json", out)
    log_event("blind_solve", task=slug, reward=out["reward"], f2p=f"{out['f2p_passed']}/{out['f2p_total']}")
    return out


def blind(adapter: dict, jobs: int = 2, only: list[str] | None = None) -> dict:
    tasks = sorted(d for d in TASKS.iterdir() if (d / "task.toml").exists() and (not only or d.name in only))
    def safe(t):
        try:
            return blind_one(adapter, t)
        except Exception as e:  # one failure must not kill the batch
            log_event("blind_error", task=t.name, error=str(e)[:300])
            return None

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(safe, tasks))
    # summary over every task that has a blind result (supports incremental re-runs)
    results = [r for r in (read_json(EVIDENCE / d.name / "blind_solve.json")
                           for d in sorted(TASKS.iterdir())) if r]
    summary = {"tasks": len(results), "mean_reward": round(sum((r["reward"] or 0) for r in results) / max(1, len(results)), 3),
               "fully_solved": sum(r["reward"] == 1.0 for r in results), "results": results}
    write_json(EVIDENCE / "blind_solve.json", summary)
    return summary
