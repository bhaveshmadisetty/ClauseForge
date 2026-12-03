"""Shared paths, config loading, subprocess helpers and the evidence ledger."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]          # repo root
FACTORY = ROOT / "factory"
TEMPLATES = FACTORY / "templates"
PROMPTS = FACTORY / "prompts"
WORK = Path(os.environ.get("TF_WORK", ROOT / "work"))
TASKS = ROOT / "tasks"                               # accepted Harbor packages (committed)
EVIDENCE = ROOT / "evidence"                         # per-task gate results + logs (committed)
LEDGER = EVIDENCE / "ledger.jsonl"


def load_adapter(repo: str) -> dict:
    a = yaml.safe_load((FACTORY / "repos" / repo / "adapter.yaml").read_text())
    a["dockerfile_template"] = (FACTORY / "repos" / repo / "Dockerfile").read_text()
    return a


def load_taxonomy() -> list[dict]:
    return yaml.safe_load((FACTORY / "taxonomy.yaml").read_text())["cells"]


def run(cmd: list[str], cwd: Path | None = None, input: str | None = None,
        timeout: int = 3600, check: bool = False) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", MSYS_NO_PATHCONV="1")
    p = subprocess.run(cmd, cwd=cwd, input=input, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=env)
    if check and p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed ({p.returncode}):\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return p


def which(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"required tool not found on PATH: {name}")
    return path


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write(path, json.dumps(obj, indent=2) + "\n")


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def log_event(kind: str, **data) -> None:
    """Append-only ledger of every pipeline step (costs, gate verdicts, decisions)."""
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": kind, **data}) + "\n")
    print(f"[{kind}] " + " ".join(f"{k}={v}" for k, v in data.items() if not isinstance(v, (dict, list))), flush=True)
