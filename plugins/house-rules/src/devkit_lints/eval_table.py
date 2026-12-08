"""Print a Markdown table of a plugin eval result (`python -m devkit_lints.eval_table RESULT.json ...`).

Each result file gives one row for each case. The model label is the name of the folder of the file.
The cost columns are in US dollars. The cost of a case adds the agent cost and the judge cost of all runs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, NamedTuple

HEADER = (
    "| Model | Case | Runs | Passed | Cost USD | Cost per run | Seconds per run | Turns per run | Errors |\n"
    "|---|---|---|---|---|---|---|---|---|"
)
USAGE_ERROR = 2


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
    """One row for each case of the result file at ``path``."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return [_row(path.parent.name, case) for case in data.get("cases", [])]


def _line(row: Row) -> str:
    return (
        f"| {row.model} | {row.case} | {row.runs} | {row.passed} | {row.cost:.4f} | {row.cost_per_run:.4f} "
        f"| {row.seconds:.1f} | {row.turns:.1f} | {row.errors} |"
    )


def markdown(table: list[Row]) -> str:
    """The rows as a Markdown table, with a total line at the end."""
    runs = sum(r.runs for r in table)
    cost = sum(r.cost for r in table)
    total = (
        f"| total | {len(table)} cases | {runs} | {sum(r.passed for r in table)} | {cost:.4f} "
        f"| {cost / runs if runs else 0.0:.4f} | | | {sum(r.errors for r in table)} |"
    )
    return "\n".join([HEADER, *(_line(r) for r in table), total])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="eval_table", description=__doc__)
    ap.add_argument("results", type=Path, nargs="+")
    args = ap.parse_args(argv)
    missing = [str(p) for p in args.results if not p.is_file()]
    if missing:
        print(f"eval_table: no result file: {', '.join(missing)}", file=sys.stderr)
        return USAGE_ERROR
    print(markdown([row for path in args.results for row in rows(path)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
