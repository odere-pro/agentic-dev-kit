"""Fix and format the one Python file that Claude just wrote, inside the project only.

PostToolUse on Write, Edit and MultiEdit. Off until `[hooks] python_fix = true`. Fails open: a hook that cannot
run never blocks. Ruff comes only from the project `.venv`. Spec: `post_edit_fix_test.py`.
"""

from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("post_edit_fix: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import hook_settings

from hook_io import SILENT, HookError, OnFailure, Outcome, project_root, read_event, run, run_tool, venv_tool

HOOK = "post_edit_fix"
EVENT = "PostToolUse"
ON_FAILURE: OnFailure = "continue"
TOOLS = frozenset({"Edit", "Write", "MultiEdit"})
SUFFIX = ".py"
TOOL_SECONDS = 4
FIX_ARGS = ("check", "--fix", "--unfixable", "F401", "--quiet", "--no-cache", "--force-exclude")
FORMAT_ARGS = ("format", "--quiet", "--no-cache", "--force-exclude")
BAD_PATH = "tool_input.file_path is not an absolute path"
UNRESOLVABLE = "tool_input.file_path cannot be resolved"


@dataclass(frozen=True)
class Facts:
    written: Path
    resolved: Path
    roots: tuple[Path, ...]
    resolved_root: Path
    is_file: bool


def decide(facts: Facts, settings: hook_settings.HookSettings) -> tuple[tuple[str, ...], ...]:
    """The ruff arguments to run, in order. Empty when the edit is not ours to touch.

    `F401` is never fixed, so an import that Claude adds before its first use stays for the next edit.
    """
    if not settings.python_fix or facts.resolved.suffix != SUFFIX or not facts.is_file:
        return ()
    if not any(facts.written.is_relative_to(r) for r in facts.roots):
        return ()
    if not facts.resolved.is_relative_to(facts.resolved_root):
        return ()
    if settings.excluded(facts.resolved.relative_to(facts.resolved_root).as_posix()):
        return ()
    target = str(facts.resolved)
    return ((*FIX_ARGS, target), (*FORMAT_ARGS, target))


def written_path(raw_path: str) -> Path:
    if not raw_path or "\0" in raw_path or not Path(raw_path).is_absolute():
        raise HookError("unreadable-input", BAD_PATH)
    return Path(os.path.normpath(raw_path))


def gather(raw_path: str, root: Path) -> Facts:
    written = written_path(raw_path)
    try:
        resolved, resolved_root = written.resolve(), root.resolve()
    except (OSError, RuntimeError, ValueError) as error:
        raise HookError("unreadable-input", UNRESOLVABLE) from error
    roots = (Path(os.path.normpath(root)), resolved_root)
    return Facts(written, resolved, roots, resolved_root, resolved.is_file())


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    event = read_event(raw)
    raw_path = event.text("tool_input", "file_path")
    if event.text("tool_name") not in TOOLS or not raw_path.endswith(SUFFIX):
        return SILENT
    written_path(raw_path)
    root = project_root(event.text("cwd"), env)
    if root is None:
        return SILENT
    commands = decide(gather(raw_path, root), hook_settings.load(root))
    ruff = venv_tool("ruff", root) if commands else None
    if ruff is None:
        return SILENT
    for command, *args in commands:
        run_tool([str(ruff), command, *hook_settings.ruff_config(root), *args], root, TOOL_SECONDS)
    return SILENT


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
