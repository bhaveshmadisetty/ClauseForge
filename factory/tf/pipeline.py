"""One taxonomy cell -> one validated Harbor task (or a logged rejection)."""
from __future__ import annotations

from .core import EVIDENCE, PROMPTS, WORK, log_event, read_json, write_json
from .llm import claude
from .package import harbor_gate, package
from .validate import evaluate, log_excerpts, run_container
from .workspace import build_mutants, fresh_worktree, source_diff, touched_outside_sources

MAX_REPAIRS = 2


def test_file_for(cell: dict) -> str:
    return f"test_feature_{cell['id'].replace('-', '_')}.py"


def run_cell(adapter: dict, cell: dict, run_harbor: bool = True, reuse: bool = False) -> dict:
    cid = cell["id"]
    test_file = test_file_for(cell)
    ev = EVIDENCE / "_cells" / cid
    wt = WORK / "gen" / cid
    reuse = reuse and (wt / "_task" / "meta.json").exists()
    if not reuse:
        wt = fresh_worktree(adapter, cid)
    prompt = (PROMPTS / "generate.md").read_text().format(
        repo=adapter["name"], base_commit=adapter["base_commit"], base_ref=adapter["base_ref"],
        repo_context=adapter["repo_context"], cell_id=cid, area=cell["area"],
        dimension=cell["dimension"], direction=cell["direction"],
        difficulty=cell.get("difficulty", "medium"), source_dirs=", ".join(adapter["source_dirs"]),
        test_file=test_file)

    cost, models, attempts = 0.0, set(), []
    if reuse:  # re-validate an existing generation (no LLM call)
        prev = read_json(ev / "session.json", {})
        session, models = prev.get("session_id"), set(prev.get("models", []))
        cost = prev.get("cost_usd", 0.0)
        session_cost = prev.get("session_cost", cost)
    else:
        gen = claude(prompt, cwd=wt)
        if gen["is_error"] or not (wt / "_task" / "meta.json").exists():
            # API error / rate limit / early stop: retry generation once in a fresh session
            log_event("generate_incomplete", cell=cid, is_error=gen["is_error"], turns=gen["turns"],
                      message=str(gen["result"])[:300])
            cost += gen["cost_usd"]
            gen = claude(prompt, cwd=wt)
        cost += gen["cost_usd"]; models.update(gen["models"])
        log_event("generate", cell=cid, cost_usd=gen["cost_usd"], turns=gen["turns"], seconds=gen["duration_s"],
                  is_error=gen["is_error"])
        session = gen["session_id"]
        session_cost = gen["cost_usd"]
        write_json(ev / "session.json", {"session_id": session, "models": gen["models"], "cost_usd": cost})

    verdict = None
    for attempt in range(MAX_REPAIRS + 1):
        meta = read_json(wt / "_task" / "meta.json", {}) or {}
        instr_path = wt / "_task" / "instruction.md"
        instruction = instr_path.read_text(encoding="utf-8") if instr_path.exists() else ""
        patch = source_diff(wt, adapter)
        stray = touched_outside_sources(wt, adapter)
        missing = [f for f in ("instruction.md", test_file, "mutants.json", "meta.json")
                   if not (wt / "_task" / f).exists()]
        if missing or not patch.strip():
            verdict = {"gates": {"G0_deliverables_present": False}, "accepted": False,
                       "findings": [f"Missing deliverables: {missing or ['reference implementation (no diff under source dirs)']}"]}
        else:
            mutants, problems = build_mutants(wt, adapter)
            vdir = ev / f"attempt{attempt}"
            run_container(adapter, vdir, test_file,
                          (wt / "_task" / test_file).read_text(encoding="utf-8"), patch, mutants)
            verdict = evaluate(vdir, test_file, meta, instruction, patch, problems)
            if stray:
                verdict["findings"].append(f"Files modified outside allowed source dirs were ignored: {stray}")
        attempts.append({"attempt": attempt, "gates": verdict["gates"], "findings": verdict["findings"]})
        log_event("validate", cell=cid, attempt=attempt, accepted=verdict["accepted"],
                  failed=[g for g, ok in verdict["gates"].items() if not ok])
        if verdict["accepted"] or attempt == MAX_REPAIRS:
            break
        fix = claude((PROMPTS / "repair.md").read_text().format(
            source_dirs=", ".join(adapter["source_dirs"]),
            findings="\n".join(f"- {f}" for f in verdict["findings"]),
            logs=log_excerpts(ev / f"attempt{attempt}", verdict) if "mutants" in verdict else "(none)"),
            cwd=wt, resume=session)
        # a resumed session reports its CUMULATIVE cost; count only the increase
        session_cost = max(session_cost, 0.0)
        cost += max(0.0, fix["cost_usd"] - session_cost); session_cost = max(session_cost, fix["cost_usd"])
        models.update(fix["models"])
        session = fix["session_id"] or session
        write_json(ev / "session.json", {"session_id": session, "models": sorted(models), "cost_usd": cost,
                                         "session_cost": session_cost})
        log_event("repair", cell=cid, attempt=attempt + 1, session_cost_usd=fix["cost_usd"],
                  is_error=fix["is_error"], turns=fix["turns"])

    record = {"cell": cid, "accepted": verdict["accepted"], "attempts": attempts,
              "llm_cost_usd": round(cost, 4), "models": sorted(models)}
    if verdict["accepted"]:
        meta = read_json(wt / "_task" / "meta.json", {})
        task_dir = package(adapter, cell, wt, patch, test_file, verdict, meta, sorted(models))
        record.update(slug=meta["slug"], task_dir=str(task_dir.relative_to(task_dir.parents[1])),
                      **{k: verdict[k] for k in ("stats", "mutants", "mutant_kill_rate", "leak_ratio",
                                                  "pruned_base_passing")},
                      gates=verdict["gates"], clauses=meta.get("clauses", []))
        if run_harbor:
            hg = harbor_gate(task_dir)
            record["harbor"] = {a: {"reward": hg[a]["reward"]} for a in ("nop", "oracle")}
            record["accepted"] = hg["passed"]
            record["gates"]["G8_harbor_nop_0_oracle_1"] = hg["passed"]
        write_json(EVIDENCE / meta["slug"] / "validation.json", record)
    write_json(ev / "record.json", record)
    log_event("cell_done", cell=cid, accepted=record["accepted"], slug=record.get("slug"),
              cost_usd=record["llm_cost_usd"])
    return record
