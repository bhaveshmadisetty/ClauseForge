"""Reward per the hackathon spec.

- any PASS_TO_PASS test not passing  -> 0.0
- otherwise                          -> fraction of FAIL_TO_PASS tests passing (1.0 when all pass)
A FAIL_TO_PASS id missing from results (e.g. its module failed to import) counts as failed,
unless the module-level collection error is recorded, which also counts as failed.
"""
import json
import sys


def grade(results, f2p, p2p):
    p2p_bad = [t for t in p2p if results.get(t) != "passed"]
    f2p_ok = [t for t in f2p if results.get(t) == "passed"]
    if p2p_bad:
        reward = 0.0
    else:
        reward = len(f2p_ok) / len(f2p) if f2p else 0.0
    return {
        "reward": round(reward, 4),
        "f2p_total": len(f2p),
        "f2p_passed": len(f2p_ok),
        "f2p_failed": sorted(set(f2p) - set(f2p_ok)),
        "p2p_total": len(p2p),
        "p2p_failed": p2p_bad[:50],
        "p2p_failed_count": len(p2p_bad),
    }


if __name__ == "__main__":
    results_path, f2p_path, p2p_path, out_dir = sys.argv[1:5]
    with open(results_path) as f:
        results = json.load(f)
    f2p = json.load(open(f2p_path))
    p2p = json.load(open(p2p_path))
    d = grade(results, f2p, p2p)
    with open(f"{out_dir}/reward.txt", "w") as f:
        f.write(str(d["reward"]))
    with open(f"{out_dir}/details.json", "w") as f:
        json.dump(d, f, indent=2)
    print(json.dumps({k: v for k, v in d.items() if k != "p2p_failed"}))
