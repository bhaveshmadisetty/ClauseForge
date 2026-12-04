"""LLM backend: Claude Code in headless mode (`claude -p`), sandboxed to file edits in one worktree."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .core import run, which

ALLOWED_TOOLS = "Read,Edit,Write,Glob,Grep"


def claude(prompt: str, cwd: Path, resume: str | None = None, timeout: int = 2400,
           model: str | None = None) -> dict:
    cmd = [which("claude"), "-p", "--output-format", "json",
           "--permission-mode", "acceptEdits",
           "--allowedTools", ALLOWED_TOOLS, "--disallowedTools", "Bash,WebFetch,WebSearch",
           "--strict-mcp-config"]
    model = model or os.environ.get("TF_MODEL")
    if model:
        cmd += ["--model", model]
    if resume:
        cmd += ["--resume", resume]
    p = run(cmd, cwd=cwd, input=prompt, timeout=timeout)
    try:
        out = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude returned non-JSON (exit {p.returncode}): {p.stdout[-1500:]} {p.stderr[-1500:]}")
    return {
        "session_id": out.get("session_id"),
        "result": out.get("result", ""),
        "is_error": out.get("is_error", False),
        "cost_usd": out.get("total_cost_usd", 0.0),
        "turns": out.get("num_turns"),
        "duration_s": round((out.get("duration_ms") or 0) / 1000, 1),
        "models": sorted((out.get("modelUsage") or {}).keys()),
        "usage": out.get("usage", {}),
    }
