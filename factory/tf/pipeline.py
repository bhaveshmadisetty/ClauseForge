"""One taxonomy cell -> one validated Harbor task (or a logged rejection)."""
from __future__ import annotations

from .core import EVIDENCE, PROMPTS, TASKS, WORK, log_event, read_json, write, write_json
from .llm import claude
from .package import harbor_gate, package
from .validate import evaluate, log_excerpts, run_container
from .workspace import build_mutants, fresh_worktree, source_diff, touched_outside_sources

MAX_REPAIRS = 2


def test_file_for(cell: dict) -> str:
    return f"test_feature_{cell['id'].replace('-', '_')}.py"


def cell_key(cell: dict, variant: int = 1) -> str:
    """Evidence/worktree key: the cell id for the first sample, `<cell>--v<n>` for further samples."""
    return cell["id"] if variant == 1 else f"{cell['id']}--v{variant}"


def avoid_list(cell: dict) -> str:
    """Features already shipped, so a new sample must differ in rule, not just in name."""
    rows = []
    for v in sorted(EVIDENCE.glob("*/validation.json")):
        r = read_json(v, {})
        if not r.get("slug") or not (TASKS / r["slug"]).exists():
            continue
        same = " (SAME cell as yours)" if r.get("cell") == cell["id"] else ""
        clauses = "; ".join(c.get("text", "") for c in r.get("clauses", []))
        rows.append(f"- `{r['slug']}`{same}: {clauses}")
    if not rows:
        return ""
    return ("## Already generated (do not repeat)\n"
            "These tasks already exist. Your feature must require a DIFFERENT rule or behaviour from every one of "
            "them, especially those in your cell: renaming an API or changing units/wording does not count. "
            "Do not reuse their slugs.\n" + "\n".join(rows) + "\n\n")


def run_cell(adapter: dict, cell: dict, run_harbor: bool = True, reuse: bool = False, variant: int = 1) -> dict:
    cid = cell["id"]
    key = cell_key(cell, variant)
    test_file = test_file_for(cell)
    ev = EVIDENCE / "_cells" / key
    wt = WORK / "gen" / key
    reuse = reuse and (wt / "_task" / "meta.json").exists()
    if not reuse:
        wt = fresh_worktree(adapter, key)
    prompt = (PROMPTS / "generate.md").read_text().format(
        repo=adapter["name"], base_commit=adapter["base_commit"], base_ref=adapter["base_ref"],
        repo_context=adapter["repo_context"], cell_id=cid, area=cell["area"],
        dimension=cell["dimension"], direction=cell["direction"],
        difficulty=cell.get("difficulty", "medium"), source_dirs=", ".join(adapter["source_dirs"]),
        test_file=test_file, avoid=avoid_list(cell) if variant > 1 else "")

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

    state = {"session": session, "session_cost": session_cost, "cost": cost, "models": models}
    verdict = validate_and_repair(adapter, cell, wt, ev, state, attempts, first_attempt=0)
    cost, models = state["cost"], state["models"]

    record = {"cell": cid, "variant": variant, "evidence_key": key, "accepted": verdict["accepted"], "attempts": attempts,
              "llm_cost_usd": round(cost, 4), "models": sorted(models)}
    if verdict["accepted"]:
        _ship(adapter, cell, wt, verdict, record, run_harbor)
    write_json(ev / "record.json", record)
    log_event("cell_done", cell=key, accepted=record["accepted"], slug=record.get("slug"),
              cost_usd=record["llm_cost_usd"])
    return record


def _ship(adapter: dict, cell: dict, wt, verdict: dict, record: dict, run_harbor: bool) -> None:
    """Package an accepted generation as a Harbor task and run the Harbor nop/oracle gate (G8)."""
    meta = read_json(wt / "_task" / "meta.json", {})
    owner = read_json(EVIDENCE / meta["slug"] / "validation.json", {})
    if owner and owner.get("evidence_key", owner.get("cell")) != record.get("evidence_key", record["cell"]):
        raise RuntimeError(f"slug {meta['slug']!r} already belongs to another task; refusing to overwrite it")
    task_dir = package(adapter, cell, wt, verdict["patch"], test_file_for(cell), verdict, meta,
                       record["models"], amendments=len(record.get("amendments", [])))
    record.update(slug=meta["slug"], task_dir=str(task_dir.relative_to(task_dir.parents[1])),
                  **{k: verdict[k] for k in ("stats", "mutants", "mutant_kill_rate", "leak_ratio",
                                              "pruned_base_passing", "counterexamples")},
                  gates=verdict["gates"], clauses=meta.get("clauses", []))
    if run_harbor:
        hg = harbor_gate(task_dir)
        record["harbor"] = {a: {"reward": hg[a]["reward"]} for a in ("nop", "oracle")}
        record["accepted"] = hg["passed"]
        record["gates"]["G8_harbor_nop_0_oracle_1"] = hg["passed"]
    write_json(EVIDENCE / meta["slug"] / "validation.json", record)


def amend_cell(adapter: dict, cell: dict, finding: str, run_harbor: bool = True) -> dict:
    """Feed an EXTERNAL finding (a reviewer's counterexample) about an accepted task back into the factory.

    The generator's own session fixes the task; the whole gate suite reruns; and the previously shipped
    reference is added as a counterexample patch that the new tests must reject (G9). Nothing is hand-edited:
    a person supplies only the finding text, which is stored with the evidence."""
    cid = cell["id"]
    ev = EVIDENCE / "_cells" / cid
    wt = WORK / "gen" / cid
    record = read_json(ev / "record.json", {})
    if not record.get("accepted") or not (wt / "_task" / "meta.json").exists():
        raise SystemExit(f"amend needs an accepted cell with its generation worktree: {cid}")
    shipped = (TASKS / record["slug"] / "solution" / "solution.patch").read_text(encoding="utf-8")
    if source_diff(wt, adapter) != shipped:
        raise SystemExit(f"worktree for {cid} no longer matches the shipped reference; refusing to amend")

    n = len(record.get("amendments", [])) + 1
    write(ev / f"amend{n}_finding.md", finding.strip() + "\n")
    prev = read_json(ev / "session.json", {})
    state = {"session": prev["session_id"], "session_cost": prev.get("session_cost", prev.get("cost_usd", 0.0)),
             "cost": 0.0, "models": set(prev.get("models", []))}
    r = _resume((PROMPTS / "amend.md").read_text().format(
        source_dirs=", ".join(adapter["source_dirs"]), test_file=test_file_for(cell), finding=finding.strip()),
        wt, state)
    log_event("amend", cell=cid, amendment=n, session_cost_usd=r["cost_usd"], turns=r["turns"], is_error=r["is_error"])

    attempts = record["attempts"]
    first = max(a["attempt"] for a in attempts) + 1
    tag = {"amendment": n}
    verdict = validate_and_repair(adapter, cell, wt, ev, state, attempts, first_attempt=first,
                                  extra_mutants={"CX_previous_reference": shipped}, tag=tag)
    gen_cost = record["llm_cost_usd"]
    record.setdefault("amendments", []).append({
        "amendment": n, "finding_file": f"evidence/_cells/{cid}/amend{n}_finding.md",
        "attempts": [a["attempt"] for a in attempts if a.get("amendment") == n],
        "accepted": verdict["accepted"], "cost_usd": round(state["cost"], 4),
        "previous_reference": f"evidence/_cells/{cid}/amend{n}_previous_reference.patch"})
    write(ev / f"amend{n}_previous_reference.patch", shipped)
    prev.update(session_id=state["session"], session_cost=state["session_cost"])
    write_json(ev / "session.json", prev)          # keep generation cost; amendment cost is reported separately
    if verdict["accepted"]:
        record["models"] = sorted(set(record["models"]) | state["models"])
        _ship(adapter, cell, wt, verdict, record, run_harbor)
    else:  # rejected amendment: the shipped task is left untouched, and the outcome is still recorded
        log_event("amend_rejected", cell=cid, amendment=n)
    record["llm_cost_usd"] = gen_cost
    write_json(ev / "record.json", record)
    if record.get("slug"):
        write_json(EVIDENCE / record["slug"] / "validation.json", record)
    log_event("amend_done", cell=cid, amendment=n, accepted=verdict["accepted"], cost_usd=round(state["cost"], 4))
    return record


def _resume(prompt: str, wt, state: dict) -> dict:
    """Continue the generator's own session; a resumed session reports CUMULATIVE cost, so count the increase."""
    r = claude(prompt, cwd=wt, resume=state["session"])
    state["session_cost"] = max(state["session_cost"], 0.0)
    state["cost"] += max(0.0, r["cost_usd"] - state["session_cost"])
    state["session_cost"] = max(state["session_cost"], r["cost_usd"])
    state["models"].update(r["models"])
    state["session"] = r["session_id"] or state["session"]
    return r


def _save_session(ev, state: dict) -> None:
    write_json(ev / "session.json", {"session_id": state["session"], "models": sorted(state["models"]),
                                     "cost_usd": state["cost"], "session_cost": state["session_cost"]})


def validate_and_repair(adapter: dict, cell: dict, wt, ev, state: dict, attempts: list,
                        first_attempt: int, extra_mutants: dict | None = None, tag: dict | None = None) -> dict:
    """Run the Docker gates; on failure feed findings back to the generator session (<= MAX_REPAIRS rounds).
    `extra_mutants` are counterexample patches (ids start with CX_) that the tests must reject (gate G9)."""
    cid, test_file = cell["id"], test_file_for(cell)
    verdict = None
    for attempt in range(first_attempt, first_attempt + MAX_REPAIRS + 1):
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
            run_container(adapter, vdir, test_file, (wt / "_task" / test_file).read_text(encoding="utf-8"),
                          patch, {**mutants, **(extra_mutants or {})})
            verdict = evaluate(vdir, test_file, meta, instruction, patch, problems)
            if stray:
                verdict["findings"].append(f"Files modified outside allowed source dirs were ignored: {stray}")
        verdict["patch"] = patch
        attempts.append({"attempt": attempt, "gates": verdict["gates"], "findings": verdict["findings"], **(tag or {})})
        log_event("validate", cell=cid, attempt=attempt, accepted=verdict["accepted"],
                  failed=[g for g, ok in verdict["gates"].items() if not ok], **(tag or {}))
        if verdict["accepted"] or attempt == first_attempt + MAX_REPAIRS:
            break
        fix = _resume((PROMPTS / "repair.md").read_text().format(
            source_dirs=", ".join(adapter["source_dirs"]),
            findings="\n".join(f"- {f}" for f in verdict["findings"]),
            logs=log_excerpts(ev / f"attempt{attempt}", verdict) if "mutants" in verdict else "(none)"),
            wt, state)
        _save_session(ev, state)
        log_event("repair", cell=cid, attempt=attempt + 1, session_cost_usd=fix["cost_usd"],
                  is_error=fix["is_error"], turns=fix["turns"], **(tag or {}))
    return verdict
