from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from devkit_lints.red_green_record import FAILED, Record, load, reading, record_path
from devkit_lints.settings import ConfigError

EXIT_OK, EXIT_MISSING, EXIT_ERROR = 0, 1, 2
PAIR = "red then green"


def shown(path: Path, root: Path) -> Path:
    return path.relative_to(root) if path.is_relative_to(root) else path


def first_bad_row(path: Path) -> str:
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or "test" not in row:
            return f"{path}:{number}: record has no 'test' field"
    return f"{path}: bad record file"


def red_line(record: Record) -> str:
    stamp = record.after_at if record.after == FAILED else record.before_at
    return f"RED   {record.test}: failed at {stamp}"


def green_line(record: Record) -> str:
    return f"GREEN {record.test}: passed at {record.after_at}"


def pair_lines(record: Record) -> list[str]:
    if reading(record) == PAIR:
        return [red_line(record), green_line(record)]
    return [f"MISSING {record.test}: {reading(record)}"]


def pair_report(req: str, records: list[Record]) -> tuple[list[str], int]:
    lines = [line for record in records for line in pair_lines(record)]
    bad = sum(1 for record in records if reading(record) != PAIR)
    if bad:
        return [*lines, f"red-green: {req} {len(records)} tests, {bad} without a red then green pair"], EXIT_MISSING
    return [*lines, f"red-green: {req} {len(records)} tests, all red then green"], EXIT_OK


def red_report(req: str, records: list[Record]) -> tuple[list[str], int]:
    failing = [r for r in records if r.after == FAILED]
    if not failing:
        return [f"red-green: {req} has no failing test"], EXIT_MISSING
    return [*(red_line(r) for r in failing), f"red-green: {req} {len(failing)} tests failing"], EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the RED and GREEN lines of the tests of one requirement.")
    parser.add_argument("--req", required=True)
    parser.add_argument("--stage", choices=["red", "green"], default="green")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        path = record_path(args.root)
        records = [r for r in load(path).values() if r.req == args.req]
    except ConfigError as exc:
        print(f"red-green: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except (ValueError, TypeError) as exc:
        print(f"red-green: bad record file: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyError:
        print(f"red-green: {first_bad_row(path)}", file=sys.stderr)
        return EXIT_ERROR
    if not records:
        print(f"red-green: no test with requirement {args.req} in {shown(path, args.root)}")
        return EXIT_MISSING
    lines, code = (red_report if args.stage == "red" else pair_report)(args.req, sorted(records, key=lambda r: r.test))
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
