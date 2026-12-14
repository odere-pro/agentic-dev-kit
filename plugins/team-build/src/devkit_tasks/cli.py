from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit_tasks import commands, tool_cli
from devkit_tasks.commands import Context, Result, ShellRunner
from devkit_tasks.fingerprint import GitRunner
from devkit_tasks.runners import DEFAULT_TIMEOUT, system_git, system_run
from devkit_tasks.state import StateError
from devkit_tasks.tasks import TaskError

BAD_INPUT = 2


def _common() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--tasks", type=Path, default=Path("TASKS.md"), help="task file, from --root when relative")
    common.add_argument("--root", type=Path, default=Path("."), help="folder where the commands run")
    common.add_argument("--state", type=Path, default=Path("out/tasks-state.json"), help="state file, from --root")
    common.add_argument(
        "--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds for each acceptance command; exit 124 after"
    )
    return common


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="devkit_tasks",
        description="Solo mode of team-run: next task, change, acceptance check, done and blocked.",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = _common()
    sub.add_parser("next", parents=[common], help="print the first open task that is not blocked; exit 3 when none")
    saver = sub.add_parser("changed", parents=[common], help="compare HEAD, dirty files and the task file")
    saver.add_argument("--save", action="store_true", help="store the new print")
    for name, text in (("check", "run the acceptance commands"), ("done", "mark a checked task done")):
        sub.add_parser(name, parents=[common], help=text).add_argument("id")
    block = sub.add_parser("block", parents=[common], help="write a task to BLOCKED.md after 2 failed rounds")
    block.add_argument("id")
    block.add_argument("--reason", required=True)
    tool_cli.add_parsers(sub)
    return ap


def _context(args: argparse.Namespace, git: GitRunner, shell: ShellRunner) -> Context:
    root: Path = args.root
    if not root.is_dir():
        raise TaskError(f"root {root} is not a folder")
    if args.timeout <= 0:
        raise TaskError(f"timeout {args.timeout} is not above 0")
    return Context(root, root / args.tasks, root / args.state, git, shell, args.timeout)


def _dispatch(args: argparse.Namespace, ctx: Context) -> Result:
    if args.cmd == "next":
        return commands.next_task(ctx)
    if args.cmd == "changed":
        return commands.changed(ctx, args.save)
    if args.cmd == "check":
        return commands.check(ctx, args.id)
    if args.cmd == "done":
        return commands.done(ctx, args.id)
    return commands.block(ctx, args.id, args.reason)


def main(argv: list[str] | None = None, *, git: GitRunner = system_git, shell: ShellRunner = system_run) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.cmd in tool_cli.COMMANDS:
            result = tool_cli.dispatch(args, git, shell)
        else:
            result = _dispatch(args, _context(args, git, shell))
    except (TaskError, StateError) as exc:
        print(f"devkit_tasks: {exc}")
        return BAD_INPUT
    for line in result.lines:
        print(line)
    return result.code


if __name__ == "__main__":
    sys.exit(main())
