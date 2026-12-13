from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

EXIT_OK, EXIT_STOP, EXIT_ERROR = 0, 1, 2
REMOTE_ARGS = ("branch", "-r", "--contains", "HEAD")
STAGED_ARGS = ("diff", "--cached", "--quiet")

GitRunner = Callable[[tuple[str, ...]], tuple[int, str]]


class GitError(Exception):
    pass


def git_runner(root: Path) -> GitRunner:
    def run(args: tuple[str, ...]) -> tuple[int, str]:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
        return done.returncode, done.stdout

    return run


def _remote_reason(git: GitRunner) -> str | None:
    code, output = git(REMOTE_ARGS)
    if code != 0:
        raise GitError(f"git {' '.join(REMOTE_ARGS)} failed (exit {code})")
    branches = [line.strip() for line in output.splitlines() if line.strip()]
    return f"HEAD is on a remote branch ({', '.join(branches)})" if branches else None


def _staged_reason(git: GitRunner) -> str | None:
    code, _ = git(STAGED_ARGS)
    if code == 0:
        return None
    if code == 1:
        return "there are staged changes"
    raise GitError(f"git {' '.join(STAGED_ARGS)} failed (exit {code})")


def amend_check(git: GitRunner, out: Callable[[str], object] = print) -> int:
    try:
        reasons = [r for r in (_remote_reason(git), _staged_reason(git)) if r]
    except GitError as err:
        print(f"ste_amend: {err}", file=sys.stderr)
        return EXIT_ERROR
    for reason in reasons:
        out(f"amend: stop: {reason}")
    if reasons:
        return EXIT_STOP
    out("amend: ok")
    return EXIT_OK
