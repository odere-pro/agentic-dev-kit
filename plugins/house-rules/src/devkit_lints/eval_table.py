from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, NamedTuple

HEADER = (
    "| Model | Case | Runs | Passed | Cost USD | Cost per run | Seconds per run | Turns per run | Errors |\n"
    "|---|---|---|---|---|---|---|---|---|"
)
USAGE_ERROR = 2
RECORD_TITLE = "# Eval record"
RECORD_INTRO = "Each row is one run of `claude plugin eval`. A case passes when each run of it passes."
RECORD_HEADER = "| Date | Model | Cases | Passed | Pass rate | Cost USD |\n|---|---|---|---|---|---|"


class Row(NamedTuple):
    model: str
    case: str
    runs: int
    passed: int
    cost: float
    cost_per_run: float
    seconds: float
    turns: float
    errors: int


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _row(model: str, case: dict[str, Any]) -> Row:
    runs = [run for arm in case.get("arms", {}).values() for run in arm]
    costs = [float(r.get("costUsd", 0)) + float(r.get("judgeCostUsd", 0)) for r in runs]
    return Row(
        model,
        str(case.get("name", "?")),
        len(runs),
        sum(1 for r in runs if r.get("passed")),
        round(sum(costs), 6),
        round(_mean(costs), 6),
        round(_mean([float(r.get("durationSeconds", 0)) for r in runs]), 1),
        round(_mean([float(r.get("turns", 0)) for r in runs]), 1),
        sum(1 for r in runs if r.get("error")),
    )


def rows(path: Path) -> list[Row]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [_row(path.parent.name, case) for case in data.get("cases", [])]


def _line(row: Row) -> str:
    return (
        f"| {row.model} | {row.case} | {row.runs} | {row.passed} | {row.cost:.4f} | {row.cost_per_run:.4f} "
        f"| {row.seconds:.1f} | {row.turns:.1f} | {row.errors} |"
    )


def markdown(table: list[Row]) -> str:
    runs = sum(r.runs for r in table)
    cost = sum(r.cost for r in table)
    total = (
        f"| total | {len(table)} cases | {runs} | {sum(r.passed for r in table)} | {cost:.4f} "
        f"| {cost / runs if runs else 0.0:.4f} | | | {sum(r.errors for r in table)} |"
    )
    return "\n".join([HEADER, *(_line(r) for r in table), total])


def summary(table: list[Row], day: str) -> str:
    passed = sum(1 for r in table if r.runs and r.passed == r.runs)
    rate = 100 * passed / len(table) if table else 0.0
    model = table[0].model if table else "?"
    return f"| {day} | {model} | {len(table)} | {passed} | {rate:.1f} % | {sum(r.cost for r in table):.4f} |"


def record(target: Path, lines: list[str]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    head = "" if target.is_file() else f"{RECORD_TITLE}\n\n{RECORD_INTRO}\n\n{RECORD_HEADER}\n"
    old = target.read_text(encoding="utf-8") if target.is_file() else ""
    sep = "" if not old or old.endswith("\n") else "\n"
    target.write_text(old + sep + head + "".join(f"{line}\n" for line in lines), encoding="utf-8")


def _day(text: str | None, today: Callable[[], date]) -> str:
    return date.fromisoformat(text).isoformat() if text else today().isoformat()


def _today() -> date:
    return datetime.now(UTC).date()


def main(argv: list[str] | None = None, today: Callable[[], date] = _today) -> int:
    ap = argparse.ArgumentParser(prog="eval_table", description="Print a Markdown table of a plugin eval result.")
    ap.add_argument("results", type=Path, nargs="+")
    ap.add_argument("--record", type=Path, help="append one row for each result to this Markdown file")
    ap.add_argument("--date", help="date of the row, YYYY-MM-DD; default is today")
    args = ap.parse_args(argv)
    missing = [str(p) for p in args.results if not p.is_file()]
    if missing:
        print(f"eval_table: no result file: {', '.join(missing)}", file=sys.stderr)
        return USAGE_ERROR
    try:
        day = _day(args.date, today)
    except ValueError:
        print(f"eval_table: --date must be YYYY-MM-DD, not {args.date}", file=sys.stderr)
        return USAGE_ERROR
    if args.record:
        record(args.record, [summary(rows(path), day) for path in args.results])
    print(markdown([row for path in args.results for row in rows(path)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
