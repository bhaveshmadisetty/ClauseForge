"""ClauseForge CLI.

  python -m tf generate [--repo click] [--cells a,b] [--jobs 4] [--no-harbor]
  python -m tf harbor   <task_dir>...         # re-run Harbor nop/oracle gate
  python -m tf crosskill [--repo click]       # behavioural-distinctness matrix across accepted tasks
  python -m tf selftest [--limit 3]           # corrupt accepted tasks on purpose; gates must reject them
  python -m tf blind [--tasks a,b]            # independent agent solves from instruction.md; Harbor grades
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
    h = sub.add_parser("harbor"); h.add_argument("tasks", nargs="+")
    x = sub.add_parser("crosskill"); x.add_argument("--repo", default="click")
    sub.add_parser("report")
    b = sub.add_parser("blind"); b.add_argument("--repo", default="click"); b.add_argument("--jobs", type=int, default=2); b.add_argument("--tasks", default="")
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
                return run_cell(adapter, cell, run_harbor=not a.no_harbor, reuse=a.reuse)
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
        r = blind(load_adapter(a.repo), a.jobs, a.tasks.split(",") if a.tasks else None)
        print(f"blind solve: mean reward {r['mean_reward']}, fully solved {r['fully_solved']}/{r['tasks']}")
    elif a.cmd == "report":
        from .report import report
        report()


if __name__ == "__main__":
    sys.exit(main())
