from __future__ import annotations

import argparse
from pathlib import Path

from devkit_tasks import drift, mode, profile
from devkit_tasks.commands import Result, ShellRunner
from devkit_tasks.fingerprint import GitRunner
from devkit_tasks.runners import DEFAULT_TIMEOUT, CommandError, Ran, run_steps, split_command, with_last_argument
from devkit_tasks.tasks import TaskError

COMMANDS = frozenset({"mode", "print", "write", "run", "run-gate", "run-proof", "run-log"})
FAILED = 1


def _runner(sub: argparse._SubParsersAction[argparse.ArgumentParser], name: str, text: str) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=text)
    parser.add_argument("--profile", type=Path, required=True, help="the team profile, from --root when relative")
    parser.add_argument("--root", type=Path, default=Path("."), help="folder where the command runs")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds; exit 124 after")
    return parser


def add_parsers(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    picker = sub.add_parser("mode", help="print the default mode from [team] mode of devkit.toml: solo, team or role")
    picker.add_argument("--root", type=Path, default=Path("."), help="folder that holds devkit.toml")
    taker = sub.add_parser("print", help="print HEAD, the dirty files and the hash of each named file")
    taker.add_argument("--root", type=Path, default=Path("."))
    taker.add_argument("--state", type=Path, default=None, help="plan state file: print its lines as SAVED")
    taker.add_argument("--base", default="", help="list each file committed since this commit")
    taker.add_argument("--version", type=int, default=0)
    taker.add_argument("--pending", default="")
    taker.add_argument("--save", action="store_true", help="write VERSION, PENDING and the print to --state")
    taker.add_argument("files", nargs="*")
    writer = sub.add_parser("write", help="write lines to a file")
    writer.add_argument("--root", type=Path, default=Path("."))
    writer.add_argument("--append", action="store_true")
    writer.add_argument("path", type=Path)
    writer.add_argument("lines", nargs="*")
    one = sub.add_parser("run", help="run one project command as an argument list, with no shell")
    one.add_argument("--root", type=Path, default=Path("."))
    one.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    one.add_argument("command")
    gate = _runner(sub, "run-gate", "run the gate command of a lane or a gate of the profile")
    choice = gate.add_mutually_exclusive_group(required=True)
    choice.add_argument("--lane")
    choice.add_argument("--gate")
    _runner(sub, "run-proof", "run the proof command of a red line").add_argument("--line", required=True)
    _runner(sub, "run-log", "run the log command of the profile with one last argument").add_argument("text")


def _print(args: argparse.Namespace, git: GitRunner) -> Result:
    state = args.root / args.state if args.state else None
    head: list[str] = []
    if args.save and state:
        head = [f"VERSION {args.version}", *([f"PENDING {args.pending}"] if args.pending else [])]
    return Result(0, tuple(drift.take_print(args.root, git, args.files, state, args.base, head)))


def _command(args: argparse.Namespace, text: str) -> tuple[str, str] | None:
    if args.cmd == "run-gate" and args.lane:
        return f"gate {args.lane}", profile.table_command(text, profile.LANE, args.lane)
    if args.cmd == "run-gate":
        return f"gate {args.gate}", profile.table_command(text, profile.GATE, args.gate)
    if args.cmd == "run-proof":
        return f"proof {args.line}", profile.table_command(text, profile.PROOF, args.line)
    found = profile.log_command(text)
    return ("log", found) if found else None


def _run(args: argparse.Namespace, shell: ShellRunner) -> Result:
    path: Path = args.root / args.profile
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise TaskError(f"cannot read the profile {path}: {exc}") from exc
    found = _command(args, text)
    if found is None:
        return Result(0, ("SKIP log: the profile has no log command",))
    return _ran(args, shell, *found)


def _ran(args: argparse.Namespace, shell: ShellRunner, label: str, command: str) -> Result:
    try:
        steps = split_command(command)
    except CommandError as exc:
        raise TaskError(f"{label}: {exc}") from exc
    ran: Ran
    if args.cmd == "run-log":
        ran = run_steps(with_last_argument(steps, args.text), args.root, args.timeout)
    else:
        ran = shell(command, args.root, args.timeout)
    verdict = f"PASS {label}: {command}" if ran.code == 0 else f"FAIL {label}: {command} (exit {ran.code})"
    code = ran.code if args.cmd == "run" else min(ran.code, FAILED)
    return Result(code, (*ran.output.splitlines(), verdict))


def dispatch(args: argparse.Namespace, git: GitRunner, shell: ShellRunner) -> Result:
    if not args.root.is_dir():
        raise TaskError(f"root {args.root} is not a folder")
    if args.cmd == "mode":
        return mode.command(args.root)
    if args.cmd == "print":
        return _print(args, git)
    if args.cmd == "write":
        drift.write_lines(args.root / args.path, args.lines, args.append)
        return Result(0, ())
    if args.timeout <= 0:
        raise TaskError(f"timeout {args.timeout} is not above 0")
    if args.cmd == "run":
        return _ran(args, shell, "run", args.command)
    return _run(args, shell)
