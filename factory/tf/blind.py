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


def grade_patch(task, patch: str, label: str) -> dict:
    """Grade any source patch against a task with Harbor's own verifier: a copy of the task gets the patch
    as its solution and is run with the `oracle` agent (which only applies it). No LLM involved."""
    trial = WORK / "grade" / label / task.name
    shutil.rmtree(trial, ignore_errors=True)
    shutil.copytree(task, trial)
    write(trial / "solution" / "solution.patch", patch)
    if not patch.strip():
        return {"task": task.name, "reward": 0.0, "f2p_passed": 0, "f2p_total": None,
                "p2p_failed_count": None, "f2p_failed": []}
    hg = harbor_gate(trial, agents=("oracle",), label=f"{label}_")
    det = hg["oracle"].get("details") or {}
    return {"task": task.name, "reward": hg["oracle"]["reward"], "patch_lines": patch.count("\n"),
            "f2p_passed": det.get("f2p_passed"), "f2p_total": det.get("f2p_total"),
            "p2p_failed_count": det.get("p2p_failed_count"), "f2p_failed": det.get("f2p_failed", [])}


def _files(solver: str) -> tuple[str, str]:
    sfx = f"_{solver}" if solver else ""
    return f"blind_solution{sfx}.patch", f"blind_solve{sfx}.json"


def blind_one(adapter: dict, task, regrade: bool = False, solver: str = "", model: str | None = None) -> dict:
    """`solver` names a second blind solver (e.g. "haiku" with model claude-haiku-5-5) so its results are
    stored next to, not over, the default solver's."""
    slug = task.name
    patch_f, json_f = _files(solver)
    if regrade:  # re-grade the saved blind patch against the task's CURRENT tests (no LLM call)
        prev = read_json(EVIDENCE / slug / json_f, {})
        patch = (EVIDENCE / slug / patch_f).read_text(encoding="utf-8")
        r = {"turns": prev.get("turns"), "is_error": prev.get("llm_is_error"), "cost_usd": prev.get("est_cost_usd"),
             "models": prev.get("models", [])}
    else:
        wt = fresh_worktree(adapter, f"blind-{solver + '-' if solver else ''}{slug}")
        instruction = (task / "instruction.md").read_text(encoding="utf-8")
        r = claude(PROMPT.format(repo=adapter["name"], source_dirs=", ".join(adapter["source_dirs"]),
                                 instruction=instruction), cwd=wt, model=model)
        patch = source_diff(wt, adapter)
    out = {**grade_patch(task, patch, f"blind-{solver}" if solver else "blind"),
           "solver": solver or "default", "models": r.get("models", []),
           "turns": r["turns"], "llm_is_error": r["is_error"], "est_cost_usd": r["cost_usd"]}
    if regrade:
        out["regraded_against_current_tests"] = True
    write(EVIDENCE / slug / patch_f, patch)
    write_json(EVIDENCE / slug / json_f, out)
    log_event("blind_solve", task=slug, solver=out["solver"], reward=out["reward"],
              f2p=f"{out['f2p_passed']}/{out['f2p_total']}")
    return out


def blind(adapter: dict, jobs: int = 2, only: list[str] | None = None, regrade: bool = False,
          solver: str = "", model: str | None = None) -> dict:
    tasks = sorted(d for d in TASKS.iterdir() if (d / "task.toml").exists() and (not only or d.name in only))
    def safe(t):
        try:
            return blind_one(adapter, t, regrade, solver, model)
        except Exception as e:  # one failure must not kill the batch
            log_event("blind_error", task=t.name, solver=solver or "default", error=str(e)[:300])
            return None

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(safe, tasks))
    # summary over every task that has a blind result (supports incremental re-runs)
    _, json_f = _files(solver)
    results = [r for r in (read_json(EVIDENCE / d.name / json_f)
                           for d in sorted(TASKS.iterdir())) if r]
    summary = {"solver": solver or "default", "tasks": len(results),
               "mean_reward": round(sum((r["reward"] or 0) for r in results) / max(1, len(results)), 3),
               "fully_solved": sum(r["reward"] == 1.0 for r in results), "results": results}
    write_json(EVIDENCE / json_f, summary)
    return summary
