from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from dataclasses import dataclass

EXIT_OVER = 1
EXIT_BAD_INPUT = 2


@dataclass(frozen=True)
class Usage:
    code: int
    cpu: float
    wall: float


def _child_cpu() -> float:
    times = os.times()
    return times.children_user + times.children_system


def measure(command: list[str]) -> Usage:
    cpu_start, wall_start = _child_cpu(), time.monotonic()
    code = subprocess.run(command, check=False).returncode
    return Usage(code=code, cpu=_child_cpu() - cpu_start, wall=time.monotonic() - wall_start)


def judge(usage: Usage, cpu_budget: float, wall_ceiling: float) -> tuple[int, str]:
    if usage.cpu > cpu_budget:
        return EXIT_OVER, f"FAIL: cpu {usage.cpu:.1f}s is over the budget of {cpu_budget:g}s"
    if usage.wall > wall_ceiling:
        return EXIT_OVER, f"FAIL: wall {usage.wall:.1f}s is over the ceiling of {wall_ceiling:g}s"
    return 0, ""


def _seconds(text: str) -> float:
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"{text} is not a positive number of seconds")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="time_budget",
        description="Run a command. Fail when the CPU time of its processes or its wall time is over a budget.",
    )
    parser.add_argument("--cpu", type=_seconds, required=True, help="CPU seconds budget, user plus system")
    parser.add_argument("--wall", type=_seconds, required=True, help="wall seconds ceiling, for a hang or a wait")
    parser.add_argument("--label", default="time_budget", help="the name at the start of the report line")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="the command after --")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give the command after --")
    try:
        usage = measure(command)
    except OSError as error:
        print(f"time_budget: cannot run {command[0]}: {error.strerror}", file=sys.stderr)
        return EXIT_BAD_INPUT
    print(f"{args.label}: cpu {usage.cpu:.1f}s (budget {args.cpu:g}s), wall {usage.wall:.1f}s (ceiling {args.wall:g}s)")
    if usage.code != 0:
        return usage.code
    code, message = judge(usage, args.cpu, args.wall)
    if message:
        print(message)
    return code


if __name__ == "__main__":
    sys.exit(main())
