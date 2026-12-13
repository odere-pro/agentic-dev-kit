from __future__ import annotations

import os
import signal
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT = 600.0
TIMEOUT_CODE = 124


@dataclass(frozen=True)
class Ran:
    code: int
    output: str = ""


def system_git(args: Sequence[str], root: Path) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    except OSError:
        return ""
    return done.stdout if done.returncode == 0 else ""


def _text(data: bytes | None) -> str:
    return (data or b"").decode("utf-8", errors="replace")


def system_shell(command: str, root: Path, timeout: float) -> Ran:
    with subprocess.Popen(
        ["sh", "-c", command],
        cwd=root,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    ) as proc:
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
            return Ran(TIMEOUT_CODE, f"{_text(out)}timed out after {timeout:g} s\n")
    return Ran(proc.returncode, _text(out))
