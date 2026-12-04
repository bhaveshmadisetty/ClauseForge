"""Git worktrees at the pinned base commit; extraction of the reference patch and mutant patches."""
from __future__ import annotations

import shutil
import threading
import time
from pathlib import Path

from .core import WORK, read_json, run, write

_GIT_LOCK = threading.Lock()   # worktree add/remove and config writes on the shared mirror are not concurrency-safe


def mirror(adapter: dict) -> Path:
    """Local clone of the repo, verified to contain the pinned base commit."""
    path = WORK / adapter["name"]
    if not (path / ".git").exists():
        WORK.mkdir(parents=True, exist_ok=True)
        run(["git", "-c", "core.autocrlf=false", "clone", "-q", adapter["repository_url"], str(path)], check=True)
    run(["git", "config", "core.autocrlf", "false"], cwd=path, check=True)
    sha = run(["git", "rev-parse", f"{adapter['base_commit']}^{{commit}}"], cwd=path, check=True).stdout.strip()
    assert sha == adapter["base_commit"], f"base commit mismatch: {sha}"
    return path


def fresh_worktree(adapter: dict, cell_id: str) -> Path:
    # the lock covers threads; separate processes sharing the mirror can still collide on git's own lock
    # files, so retry a few times before giving up
    for attempt in range(4):
        try:
            with _GIT_LOCK:
                return _fresh_worktree(adapter, cell_id)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def _fresh_worktree(adapter: dict, cell_id: str) -> Path:
    repo = mirror(adapter)
    wt = WORK / "gen" / cell_id
    if wt.exists():
        run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo)
        shutil.rmtree(wt, ignore_errors=True)
    run(["git", "worktree", "prune"], cwd=repo)
    run(["git", "worktree", "add", "-q", "--detach", str(wt), adapter["base_commit"]], cwd=repo, check=True)
    return wt


def source_diff(wt: Path, adapter: dict) -> str:
    dirs = adapter["source_dirs"]
    run(["git", "add", "-N", "--", *dirs], cwd=wt)          # include new files in the diff
    return run(["git", "diff", "--no-color", "--", *dirs], cwd=wt, check=True).stdout


def touched_outside_sources(wt: Path, adapter: dict) -> list[str]:
    out = run(["git", "status", "--porcelain"], cwd=wt).stdout.splitlines()
    files = [l[3:].strip() for l in out]
    return [f for f in files if not f.startswith("_task") and
            not any(f.startswith(d) for d in adapter["source_dirs"])]


def build_mutants(wt: Path, adapter: dict) -> tuple[dict[str, str], list[str]]:
    """Apply each near-miss find/replace to the reference, diff it vs base, then restore."""
    mutants = read_json(wt / "_task" / "mutants.json", []) or []
    patches, problems = {}, []
    for i, m in enumerate(mutants):
        mid = f"{m.get('clause', 'X')}_{i}"
        f = wt / m.get("file", "")
        if not f.is_file():
            problems.append(f"mutant {mid}: file {m.get('file')!r} does not exist")
            continue
        original = f.read_text(encoding="utf-8")
        n = original.count(m.get("find", "\0"))
        if n != 1 or not m.get("find"):
            problems.append(f"mutant {mid}: `find` text occurs {n} times in {m['file']} (must be exactly 1)")
            continue
        mutated = original.replace(m["find"], m.get("replace", ""), 1)
        if mutated == original:
            problems.append(f"mutant {mid}: replace is identical to find")
            continue
        write(f, mutated)
        try:
            patches[mid] = source_diff(wt, adapter)
        finally:
            write(f, original)
    return patches, problems
