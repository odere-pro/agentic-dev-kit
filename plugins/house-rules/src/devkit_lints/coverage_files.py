from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path, PurePosixPath

from devkit_lints.import_graph import SKIP_PARTS, is_test_file

DEFAULT_MIN = 80.0


def _counts(row: object) -> float | None:
    summary = row.get("summary") if isinstance(row, dict) else None
    value = summary.get("percent_covered") if isinstance(summary, dict) else None
    return float(value) if isinstance(value, int | float) else None


def _is_plugin_module(name: str) -> bool:
    path = PurePosixPath(name)
    parts = path.parts
    if len(parts) < 3 or parts[0] != "plugins":
        return False
    return not (SKIP_PARTS & set(parts[2:-1])) and not is_test_file(Path(path.name))


def below(report: dict[str, object], floor: float) -> list[tuple[str, float]]:
    files = report.get("files")
    if not isinstance(files, dict):
        raise ValueError("the coverage report has no 'files' table")
    low: list[tuple[str, float]] = []
    for name, row in sorted(files.items()):
        percent = _counts(row)
        if percent is None:
            raise ValueError(f"{name}: no percent_covered in the coverage report")
        if _is_plugin_module(name) and percent < floor:
            low.append((name, percent))
    return low


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Each plugin module has at least the floor of line and branch coverage.")
    ap.add_argument("report", type=Path, help="coverage JSON report, from `coverage json`")
    ap.add_argument("--min", type=float, default=DEFAULT_MIN, help="floor in percent for each module")
    args = ap.parse_args(argv)
    try:
        data = json.loads(args.report.read_text(encoding="utf-8"))
        low = below(data if isinstance(data, dict) else {}, args.min)
    except (OSError, ValueError) as exc:
        print(f"coverage-files: {exc}", file=sys.stderr)
        return 2
    for name, percent in low:
        print(f"{name}: CV-01 coverage {percent:.1f}% is below {args.min:g}%")
    print(f"coverage-files: {len(low)} modules below {args.min:g}%")
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
