"""Shared edge for the work-log hooks: read the event, answer in Claude Code's JSON shapes.

Standard library only. The guard hook fails closed, but only one time in a row: an internal error blocks
with one reason, and the next error lets the edit through.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

CONFIG_FILE = "devkit.toml"


def project_root() -> Path:
    raw = os.environ.get("APPROVAL_GUARD_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(raw).resolve() if raw else Path.cwd().resolve()


def worklog_setting(root: Path, key: str, default: str) -> str:
    path = root / CONFIG_FILE
    if not path.is_file():
        return default
    with path.open("rb") as handle:
        table = tomllib.load(handle).get("worklog", {})
    return str(table.get(key, default)) if isinstance(table, dict) else default


def read_event(stream: Any = None) -> dict[str, Any]:
    raw = (stream or sys.stdin).read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("event is not a JSON object")
    return data


def block(reason: str) -> str:
    return json.dumps({"decision": "block", "reason": reason})


def error_marker(state_env: str, state_name: str) -> Path:
    return Path(os.environ.get(state_env) or tempfile.gettempdir()) / state_name


def fail_closed_once(marker: Path, hook_name: str, exc: Exception, retry: str) -> str:
    if marker.exists():
        return ""
    try:
        marker.touch()
    except OSError:
        return ""
    return block(f"{hook_name} could not run ({type(exc).__name__}). {retry}")
