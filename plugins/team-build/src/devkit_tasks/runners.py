from __future__ import annotations

import os
import re
import shlex
import signal
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT = 600.0
TIMEOUT_CODE = 124
NOT_FOUND_CODE = 127
BAD_COMMAND_CODE = 2
SEPARATORS = frozenset({"&&", ";"})
OPERATOR_CHARS = frozenset("|&<>();")
SETTING = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")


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


class CommandError(ValueError):
    pass


@dataclass(frozen=True)
class Step:
    argv: tuple[str, ...]
    env: tuple[tuple[str, str], ...]


def _tokens(command: str) -> list[str]:
    if "$(" in command or "`" in command:
        raise CommandError(f"'{command}' uses $(...) or a backtick, and no shell runs the command")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        raise CommandError(f"'{command}' does not parse: a quote is not closed") from None


def _step(words: list[str], command: str) -> Step:
    env = []
    while words and SETTING.match(words[0]):
        name, _, value = words.pop(0).partition("=")
        env.append((name, value))
    if not words:
        raise CommandError(f"'{command}' has an empty part before or after && or ;")
    return Step(tuple(words), tuple(env))


def split_command(command: str) -> tuple[Step, ...]:
    steps: list[Step] = []
    words: list[str] = []
    for token in [*_tokens(command), ";"]:
        if token in SEPARATORS:
            steps.append(_step(words, command))
            words = []
        elif token and set(token) <= OPERATOR_CHARS:
            raise CommandError(f"'{command}' holds a pipe or a redirect ({token}): use one command, or && and ;")
        else:
            words.append(token)
    return tuple(steps)


def _run_step(step: Step, root: Path, deadline: float, clock: Callable[[], float]) -> Ran:
    try:
        proc = subprocess.Popen(
            list(step.argv),
            cwd=root,
            env={**os.environ, **dict(step.env)},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    except OSError:
        return Ran(NOT_FOUND_CODE, f"{step.argv[0]}: not found\n")
    with proc:
        try:
            out, _ = proc.communicate(timeout=max(deadline - clock(), 0.0))
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
            return Ran(TIMEOUT_CODE, _text(out))
    return Ran(proc.returncode, _text(out))


def system_run(command: str, root: Path, timeout: float) -> Ran:
    try:
        steps = split_command(command)
    except CommandError as exc:
        return Ran(BAD_COMMAND_CODE, f"{exc}\n")
    return run_steps(steps, root, timeout)


def with_last_argument(steps: tuple[Step, ...], argument: str) -> tuple[Step, ...]:
    last = steps[-1]
    return (*steps[:-1], Step((*last.argv, argument), last.env))


def run_steps(steps: Sequence[Step], root: Path, timeout: float, clock: Callable[[], float] = time.monotonic) -> Ran:
    deadline = clock() + timeout
    output = ""
    for step in steps:
        ran = _run_step(step, root, deadline, clock)
        output += ran.output
        if ran.code == TIMEOUT_CODE:
            return Ran(TIMEOUT_CODE, f"{output}timed out after {timeout:g} s\n")
        if ran.code != 0:
            return Ran(ran.code, output)
    return Ran(0, output)
