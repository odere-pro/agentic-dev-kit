"""Keep Claude working one time while ruff finds problems in the Python files that git lists as changed.

Stop. Off until `[hooks] stop_check = true`. Fails open: a hook that cannot run never holds Claude in the turn.
Runs no tests. Git runs no program from the repo settings, and ruff comes only from the project `.venv`.
Spec: `stop_check_test.py`.
"""

from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("stop_check: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

from collections.abc import Mapping
from pathlib import Path

import hook_settings

from hook_io import (
    SILENT,
    HookError,
    OnFailure,
    Outcome,
    block,
    git_argv,
    path_tool,
    project_root,
    read_event,
    run,
    run_tool,
    venv_tool,
)

HOOK = "stop_check"
EVENT = "Stop"
ON_FAILURE: OnFailure = "continue"
GIT_SECONDS = 2
CHECK_SECONDS = 4
MAX_FILES = 200
MAX_LINES = 40
TOP = ("rev-parse", "--show-toplevel")
STATUS = ("status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=all", "--", "*.py")
CHECK = ("--no-cache", "--force-exclude", "--output-format", "concise", "--")
FAILED = (
    "ruff finds problems in the Python files you changed. Fix them before you finish. If a "
    "problem is not from your change, say so in your answer.\n{lines}"
)


def decide(passed: bool, output: str) -> Outcome:
    if passed:
        return SILENT
    return block(FAILED.format(lines="\n".join(output.strip().splitlines()[-MAX_LINES:])))


def parse_status(output: str) -> tuple[str, ...]:
    """Paths from `git status --porcelain=v1 -z`. A rename carries the old path next. A delete is dropped."""
    names: list[str] = []
    skip = False
    for entry in output.split("\0"):
        if skip:
            skip = False
            continue
        if len(entry) < 4:
            continue
        code, name = entry[:2], entry[3:]
        skip = "R" in code or "C" in code
        if "D" not in code:
            names.append(name)
    return tuple(names)


def kept_files(top: Path, names: tuple[str, ...], settings: hook_settings.HookSettings) -> tuple[str, ...]:
    """Regular `.py` files that stay inside the repo after links are followed, and that no pattern excludes."""
    real_top = top.resolve()
    kept = [
        name
        for name in names
        if name.endswith(".py")
        and not settings.excluded(name)
        and (top / name).resolve().is_relative_to(real_top)
        and (top / name).is_file()
    ]
    return tuple(kept[:MAX_FILES])


def is_repo_top(git: Path, root: Path) -> bool:
    """A repo that starts above the project is not the project's repo: its settings and files stay out."""
    done = run_tool(git_argv(git, *TOP), root, GIT_SECONDS)
    found = done.stdout.strip()
    return done.returncode == 0 and bool(found) and Path(found).resolve() == root.resolve()


def changed_files(git: Path, top: Path, settings: hook_settings.HookSettings) -> tuple[str, ...]:
    done = run_tool(git_argv(git, *STATUS), top, GIT_SECONDS)
    if done.returncode != 0:
        raise HookError("tool-failed", f"git exited {done.returncode}", "Run git status by hand")
    return kept_files(top, parse_status(done.stdout), settings)


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    event = read_event(raw)
    if event.get("stop_hook_active") is True:
        return SILENT
    root = project_root(event.text("cwd"), env)
    if root is None:
        return SILENT
    settings = hook_settings.load(root)
    git, ruff = path_tool("git", root), venv_tool("ruff", root)
    if not settings.stop_check or not git or not ruff or not is_repo_top(git, root):
        return SILENT
    files = changed_files(git, root, settings)
    if not files:
        return SILENT
    done = run_tool([str(ruff), "check", *hook_settings.ruff_config(root), *CHECK, *files], root, CHECK_SECONDS)
    if done.returncode not in (0, 1):
        raise HookError("tool-failed", f"ruff exited {done.returncode}", "Run ruff check by hand")
    return decide(done.returncode == 0, done.stdout)


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
