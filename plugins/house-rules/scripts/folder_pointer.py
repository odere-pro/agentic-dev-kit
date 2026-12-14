from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("folder_pointer: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

import hashlib
import os
import re
import stat
import tempfile
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from hook_io import SILENT, HookError, OnFailure, Outcome, inform, project_root, read_event, run

HOOK = "folder_pointer"
EVENT = "PreToolUse"
ON_FAILURE: OnFailure = "continue"
TOOLS = frozenset({"Edit", "Write", "MultiEdit"})
CONFIG = "devkit.toml"
DEFAULT_ROOTS = ("src",)
STATE_DIR = "house-rules-folder-pointer"
PRIVATE_DIR = 0o700
PRIVATE_FILE = 0o600
OPEN_BITS = 0o077
HEAD_LINES = 8
DESCRIPTION = re.compile(r'^description:\s*"([^"\\]*)"\s*$')


def settings(root: Path) -> dict[str, Any] | None:
    path = root / CONFIG
    if not path.is_file():
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise HookError("bad-config", f"{CONFIG} cannot be read ({type(error).__name__})", f"Fix {CONFIG}") from error
    return data if isinstance(data.get("context"), dict) else None


def feature_roots(data: Mapping[str, Any]) -> tuple[str, ...]:
    table = data.get("structure", {})
    roots = table.get("roots", list(DEFAULT_ROOTS)) if isinstance(table, dict) else list(DEFAULT_ROOTS)
    if not isinstance(roots, list) or not all(isinstance(r, str) for r in roots):
        raise HookError("bad-config", f"{CONFIG} [structure] key roots is not a list of strings", f"Fix {CONFIG}")
    return tuple(r for r in roots if not r.startswith("/") and ".." not in Path(r).parts)


def feature_folder(root: Path, target: Path, patterns: tuple[str, ...]) -> Path | None:
    for pattern in patterns:
        for top in sorted(root.glob(pattern)):
            if not top.is_dir() or not target.is_relative_to(top):
                continue
            parts = target.relative_to(top).parts
            if len(parts) > 1:
                return top / parts[0]
    return None


def description(agents: Path) -> str:
    try:
        head = agents.read_text(encoding="utf-8", errors="replace").splitlines()[:HEAD_LINES]
    except OSError:
        return ""
    return next((m.group(1) for line in head if (m := DESCRIPTION.match(line))), "")


def state_dir() -> Path:
    uid = os.getuid()
    folder = Path(tempfile.gettempdir()) / f"{STATE_DIR}-{uid}"
    folder.mkdir(mode=PRIVATE_DIR, parents=True, exist_ok=True)
    info = os.lstat(folder)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != uid or info.st_mode & OPEN_BITS:
        raise OSError(f"{folder.name} is not a private folder")
    return folder


def state_file(session: str, root: Path) -> Path:
    key = hashlib.sha256(f"{session}\0{root}".encode()).hexdigest()[:32]
    return state_dir() / f"{key}.txt"


def first_time(state: Path, folder: str) -> bool:
    try:
        handle = os.open(state, os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, PRIVATE_FILE)
        with os.fdopen(handle, "r+", encoding="utf-8") as out:
            if folder in out.read().splitlines():
                return False
            out.write(folder + "\n")
    except OSError:
        return False
    return True


def pointer(root: Path, target: Path, session: str) -> Outcome:
    data = settings(root)
    if data is None:
        return SILENT
    folder = feature_folder(root, target, feature_roots(data))
    agents = folder / "AGENTS.md" if folder else None
    if folder is None or agents is None or not agents.is_file():
        return SILENT
    rel = agents.relative_to(root).as_posix()
    try:
        state = state_file(session, root)
    except OSError:
        return SILENT
    if not first_time(state, rel):
        return SILENT
    about = description(agents)
    return inform(f"Folder rules for this edit: {rel}." + (f" {about}" if about else ""))


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    event = read_event(raw)
    raw_path = event.text("tool_input", "file_path")
    if event.text("tool_name") not in TOOLS or not raw_path or not Path(raw_path).is_absolute():
        return SILENT
    root = project_root(event.text("cwd"), env)
    if root is None:
        return SILENT
    target = Path(os.path.normpath(raw_path))
    if not target.is_relative_to(root):
        return SILENT
    session = event.text("session_id")
    return pointer(root, target, session) if session else SILENT


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
