from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from devkit_tasks import fingerprint, state
from devkit_tasks.blocked import MAX_ROUNDS, appended, blocked_ids, entry
from devkit_tasks.fingerprint import Fingerprint, GitRunner, relative
from devkit_tasks.runners import DEFAULT_TIMEOUT, CommandError, Ran, split_command
from devkit_tasks.state import Check
from devkit_tasks.tasks import DONE, OPEN, Task, TaskError, parse, set_status

ShellRunner = Callable[[str, Path, float], Ran]
EXIT_NONE_OPEN = 3
TAIL_LINES = 5
INDENT = "    "


@dataclass(frozen=True)
class Context:
    root: Path
    tasks: Path
    state: Path
    git: GitRunner
    shell: ShellRunner
    timeout: float = DEFAULT_TIMEOUT

    @property
    def blocked(self) -> Path:
        return self.tasks.with_name("BLOCKED.md")


@dataclass(frozen=True)
class Result:
    code: int
    lines: tuple[str, ...]


def _read(path: Path, what: str) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise TaskError(f"cannot read {what} {path}: {exc}") from exc


def _write(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def _find(tasks: tuple[Task, ...], task_id: str) -> Task:
    for task in tasks:
        if task.id == task_id:
            return task
    raise TaskError(f"unknown task id {task_id!r}")


def _blocked(ctx: Context) -> frozenset[str]:
    return blocked_ids(_read(ctx.blocked, "blocked file")) if ctx.blocked.is_file() else frozenset()


def _print(ctx: Context) -> Fingerprint:
    return fingerprint.take(ctx.root, ctx.tasks, ctx.git, (ctx.state, ctx.blocked, ctx.tasks))


def _tail(ran: Ran) -> tuple[str, ...]:
    if ran.code == 0:
        return ()
    return tuple(f"{INDENT}{line}" for line in ran.output.rstrip().splitlines()[-TAIL_LINES:])


def _round_line(rounds: int) -> str:
    if rounds >= MAX_ROUNDS:
        return f"round {MAX_ROUNDS} of {MAX_ROUNDS}, block the task"
    return f"round {rounds} of {MAX_ROUNDS}"


def next_task(ctx: Context) -> Result:
    tasks = parse(_read(ctx.tasks, "task file"))
    blocked = _blocked(ctx)
    for task in tasks:
        if task.status == OPEN and task.id not in blocked:
            commands = tuple(f"command: {c}" for c in task.commands)
            return Result(0, (f"id: {task.id}", f"title: {task.title}", *commands))
    return Result(EXIT_NONE_OPEN, ("no task is open",))


def changed(ctx: Context, save: bool) -> Result:
    current = state.load(ctx.state)
    now = _print(ctx)
    lines = fingerprint.report(fingerprint.compare(current.fingerprint, now))
    if save:
        state.save(ctx.state, current.with_fingerprint(now))
        lines = (*lines, f"saved: {relative(ctx.root, ctx.state)}")
    return Result(0, lines)


def check(ctx: Context, task_id: str) -> Result:
    task = _find(parse(_read(ctx.tasks, "task file")), task_id)
    if not task.commands:
        raise TaskError(f"task {task_id} has no acceptance commands")
    for command in task.commands:
        try:
            split_command(command)
        except CommandError as exc:
            raise TaskError(f"task {task_id}: {exc}") from None
    runs = tuple(ctx.shell(command, ctx.root, ctx.timeout) for command in task.commands)
    codes = tuple(ran.code for ran in runs)
    passed = all(code == 0 for code in codes)
    updated = state.load(ctx.state).with_check(task_id, Check(passed=passed, row=task.digest, codes=codes))
    state.save(ctx.state, updated)
    if passed:
        return Result(0, (*(f"0 {command}" for command in task.commands), "PASS"))
    lines = [line for ran, cmd in zip(runs, task.commands, strict=True) for line in (f"{ran.code} {cmd}", *_tail(ran))]
    return Result(1, (*lines, "FAIL", _round_line(updated.rounds[task_id])))


def done(ctx: Context, task_id: str) -> Result:
    text = _read(ctx.tasks, "task file")
    task = _find(parse(text), task_id)
    if task.status == DONE:
        return Result(0, (f"done: {task_id}",))
    current = state.load(ctx.state)
    last = current.checks.get(task_id)
    if last is None or not last.passed or last.row != task.digest:
        return Result(1, (f"refused: run check {task_id} first; no passed check matches the row as it is now",))
    _write(ctx.tasks, set_status(text, task_id, DONE))
    state.save(ctx.state, current.with_fingerprint(_print(ctx)))
    return Result(0, (f"done: {task_id}",))


def block(ctx: Context, task_id: str, reason: str) -> Result:
    if not reason.strip():
        raise TaskError("the reason is empty")
    _find(parse(_read(ctx.tasks, "task file")), task_id)
    if task_id in _blocked(ctx):
        return Result(1, (f"refused: {task_id} is in {ctx.blocked.name} already",))
    current = state.load(ctx.state)
    rounds = current.rounds.get(task_id, 0)
    if rounds < MAX_ROUNDS:
        return Result(1, (f"refused: {task_id} has {rounds} failed rounds; {MAX_ROUNDS} are needed",))
    last = current.checks.get(task_id)
    old = _read(ctx.blocked, "blocked file") if ctx.blocked.is_file() else ""
    _write(ctx.blocked, appended(old, entry(task_id, last.codes if last else (), reason)))
    return Result(0, (f"blocked: {task_id}",))
