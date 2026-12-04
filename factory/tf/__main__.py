"""ClauseForge CLI.

  python -m tf generate [--repo click] [--cells a,b] [--jobs 4] [--no-harbor] [--variant 2]
  python -m tf harbor   <task_dir>...         # re-run Harbor nop/oracle gate
  python -m tf crosskill [--repo click]       # behavioural-distinctness matrix across accepted tasks
  python -m tf selftest [--limit 3]           # corrupt accepted tasks on purpose; gates must reject them
  python -m tf blind [--tasks a,b] [--regrade] # independent agent solves from instruction.md; Harbor grades
  python -m tf amend --cell C --finding-file F # external counterexample -> generator fixes -> all gates + G9
  python -m tf grade <task_dir> <patch> --label L   # grade any patch on a task with Harbor's verifier
  python -m tf report                        # aggregate evidence -> REPORT.md
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .core import load_adapter, load_taxonomy, log_event


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tf")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate"); g.add_argument("--repo", default="click")
    g.add_argument("--cells", default=""); g.add_argument("--jobs", type=int, default=3)
    g.add_argument("--no-harbor", action="store_true")
    g.add_argument("--reuse", action="store_true", help="re-validate existing generations without calling the LLM")
    g.add_argument("--variant", type=int, default=1,
                   help="draw sample N from each cell (N>1 is told every existing task, and must differ from them)")
    h = sub.add_parser("harbor"); h.add_argument("tasks", nargs="+")
    x = sub.add_parser("crosskill"); x.add_argument("--repo", default="click")
    sub.add_parser("report")
    b = sub.add_parser("blind"); b.add_argument("--repo", default="click"); b.add_argument("--jobs", type=int, default=2); b.add_argument("--tasks", default="")
    b.add_argument("--regrade", action="store_true", help="re-grade saved blind patches, no LLM call")
    b.add_argument("--solver", default="", help="name for a second blind solver; results stored separately")
    b.add_argument("--model", default=None, help="model for this solver, e.g. claude-haiku-5-5")
    b.add_argument("--repeats", type=int, default=0,
                   help="targeted follow-up: N fresh attempts stored as <solver>-r1..rN")
    am = sub.add_parser("amend"); am.add_argument("--repo", default="click"); am.add_argument("--cell", required=True)
    am.add_argument("--finding-file", required=True); am.add_argument("--no-harbor", action="store_true")
    au = sub.add_parser("audit"); au.add_argument("--repo", default="click"); au.add_argument("--jobs", type=int, default=3)
    au.add_argument("--tasks", default=""); au.add_argument("--summarise", action="store_true",
                                                             help="only re-read results and dispositions")
    gr = sub.add_parser("grade"); gr.add_argument("task"); gr.add_argument("patch"); gr.add_argument("--label", required=True)
    st = sub.add_parser("selftest"); st.add_argument("--repo", default="click"); st.add_argument("--limit", type=int, default=3)
    a = ap.parse_args(argv)

    if a.cmd == "generate":
        from .pipeline import run_cell
        from .validate import ensure_image
        adapter = load_adapter(a.repo)
        cells = load_taxonomy()
        if a.cells:
            want = a.cells.split(",")
            cells = [c for c in cells if c["id"] in want]
        ensure_image(adapter)
        log_event("batch_start", repo=a.repo, cells=[c["id"] for c in cells])

        def safe(cell):
            try:
                return run_cell(adapter, cell, run_harbor=not a.no_harbor, reuse=a.reuse, variant=a.variant)
            except Exception as e:  # one bad cell must not kill the batch
                log_event("cell_error", cell=cell["id"], error=str(e)[:500])
                return {"cell": cell["id"], "accepted": False, "error": str(e)[:500]}

        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            results = list(pool.map(safe, cells))
        ok = [r for r in results if r.get("accepted")]
        log_event("batch_done", accepted=len(ok), total=len(results))
    elif a.cmd == "harbor":
        from .package import harbor_gate
        for t in a.tasks:
            print(t, harbor_gate(Path(t)))
    elif a.cmd == "crosskill":
        from .crosskill import crosskill
        crosskill(load_adapter(a.repo))
    elif a.cmd == "selftest":
        from .selftest import selftest
        r = selftest(load_adapter(a.repo), a.limit)
        print(f"caught {r['caught']}/{r['total']}")
    elif a.cmd == "blind":
        from .blind import blind
        if a.repeats:
            for i in range(1, a.repeats + 1):
                r = blind(load_adapter(a.repo), a.jobs, a.tasks.split(",") if a.tasks else None, False,
                          f"{a.solver or 'default'}-r{i}", a.model)
                print(f"blind solve [{r['solver']}]: mean reward {r['mean_reward']}, fully solved {r['fully_solved']}/{r['tasks']}")
            return
        r = blind(load_adapter(a.repo), a.jobs, a.tasks.split(",") if a.tasks else None, a.regrade,
                  a.solver, a.model)
        print(f"blind solve [{r['solver']}]:mean reward {r['mean_reward']}, fully solved {r['fully_solved']}/{r['tasks']}")
    elif a.cmd == "amend":
        from .pipeline import amend_cell
        cell = next(c for c in load_taxonomy() if c["id"] == a.cell)
        r = amend_cell(load_adapter(a.repo), cell, Path(a.finding_file).read_text(encoding="utf-8"),
                       run_harbor=not a.no_harbor)
        last = r["amendments"][-1]
        print(f"amendment {last['amendment']}: accepted={last['accepted']} gates={r.get('gates')}")
    elif a.cmd == "audit":
        from .audit import audit, summarise
        r = summarise() if a.summarise else audit(load_adapter(a.repo), a.jobs, a.tasks.split(",") if a.tasks else None)
        print(f"audit: {r['tasks']} tasks, {r['probes']} probes, {r['agree']} agree with the reference, "
              f"{r['disagree']} disagree, {r['ambiguities']} ambiguities noted")
    elif a.cmd == "grade":
        from .blind import grade_patch
        from .core import EVIDENCE, write_json
        r = grade_patch(Path(a.task), Path(a.patch).read_text(encoding="utf-8"), a.label)
        write_json(EVIDENCE / Path(a.task).name / f"grade_{a.label}.json", {**r, "patch": a.patch})
        print(f"{r['task']} [{a.label}] reward={r['reward']} feature tests {r['f2p_passed']}/{r['f2p_total']} "
              f"regressions={r['p2p_failed_count']} failing={[t.split('::')[-1] for t in r['f2p_failed']]}")
    elif a.cmd == "report":
        from .report import report
        report()


if __name__ == "__main__":
    sys.exit(main())
