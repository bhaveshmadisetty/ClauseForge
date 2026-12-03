"""Cross-kill matrix: does task B's reference solution satisfy task A's tests?

If B's solution passes A's fail-to-pass tests, the two tasks are not behaviourally distinct.
The matrix is the evidence that tasks differ in behaviour, not wording.
"""
from __future__ import annotations

from .core import EVIDENCE, TASKS, log_event, read_json, write_json
from .validate import run_container


def crosskill(adapter: dict) -> dict:
    tasks = sorted(d for d in TASKS.iterdir() if (d / "task.toml").exists())
    patches = {t.name: (t / "solution" / "solution.patch").read_text(encoding="utf-8") for t in tasks}
    matrix = {}
    for a in tasks:
        test_file = next(p.name for p in (a / "tests").glob("test_feature_*.py"))
        f2p = read_json(a / "tests" / "fail_to_pass.json", [])
        vdir = EVIDENCE / "_crosskill" / a.name
        others = {k: v for k, v in patches.items() if k != a.name}
        run_container(adapter, vdir, test_file, (a / "tests" / test_file).read_text(encoding="utf-8"),
                      patches[a.name], {}, cross=others)
        row = {}
        for b in others:
            res = read_json(vdir / "out" / f"x_{b}.json")
            if res is None:
                row[b] = None                                    # patch did not apply alone
            else:
                row[b] = round(sum(res.get(t) == "passed" for t in f2p) / len(f2p), 3)
        matrix[a.name] = row
        log_event("crosskill_row", task=a.name, max_pass_by_other=max([v for v in row.values() if v is not None] or [0]))
    flat = [v for r in matrix.values() for v in r.values() if v is not None]
    summary = {"tasks": len(tasks), "pairs": len(flat),
               "pairs_fully_solved_by_other": sum(v == 1.0 for v in flat),
               "max_cross_pass_rate": max(flat or [0]),
               "matrix": matrix}
    write_json(EVIDENCE / "crosskill.json", summary)
    return summary
