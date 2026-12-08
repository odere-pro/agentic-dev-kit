"""Acceptance status: the requirement trace plus the approval of each acceptance intent.

Builds the trace in process, then changes the status `traced` to `intent not approved` for each ID whose
acceptance entry has no approved_by or no approved_on. The file is `[worklog] acceptance` in `devkit.toml`.
By default the unapproved IDs print as a count. With --strict, exit 1 while a Must is in that state.
A missing file counts as no approval. A bad file exits 2. Prints IDs, counts and statuses, never file content.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

import devkit_config
from devkit_worklog import trace
from devkit_worklog.config import Config

EXIT_OK, EXIT_UNAPPROVED, EXIT_ERROR = 0, 1, 2
TRACED = "traced"
NOT_APPROVED = "intent not approved"
ID_COLUMN, TESTS_COLUMN, STATUS_COLUMN = 0, 2, 4


def is_approved(entry: dict[str, Any]) -> bool:
    return bool(str(entry.get("approved_by") or "").strip() and str(entry.get("approved_on") or "").strip())


def load_approved_ids(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(entry["id"]) for entry in raw.get("requirements", []) if is_approved(entry)}


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_data_row(cfg: Config, line: str) -> bool:
    cells = split_row(line)
    return line.startswith("|") and len(cells) > STATUS_COLUMN and bool(re.fullmatch(cfg.ref_core, cells[ID_COLUMN]))


def mark_row(line: str, approved: set[str]) -> tuple[str, str | None]:
    cells = split_row(line)
    has_tests = cells[TESTS_COLUMN].isdigit() and int(cells[TESTS_COLUMN]) > 0
    if cells[STATUS_COLUMN] != TRACED or not has_tests or cells[ID_COLUMN] in approved:
        return line, None
    return "| " + " | ".join([*cells[:STATUS_COLUMN], NOT_APPROVED]) + " |", cells[ID_COLUMN]


def apply_intent(cfg: Config, text: str, approved: set[str]) -> tuple[str, list[str]]:
    lines: list[str] = []
    unapproved: list[str] = []
    for line in text.splitlines():
        marked, flagged = mark_row(line, approved) if is_data_row(cfg, line) else (line, None)
        lines.append(marked)
        if flagged:
            unapproved.append(flagged)
    return "\n".join(lines) + "\n", unapproved


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="devkit_worklog.acceptance", description=__doc__)
    parser.add_argument("--app", required=True)
    parser.add_argument("--strict", action="store_true", help="exit 1 while a Must is not approved")
    args = parser.parse_args(argv)
    cfg = Config.for_root((root or devkit_config.project_root()).resolve())
    if args.app not in cfg.apps:
        sys.stderr.write(f"acceptance: unknown app {args.app}; [project] apps lists: {', '.join(cfg.apps) or 'none'}\n")
        return EXIT_ERROR
    try:
        approved = load_approved_ids(cfg.path("acceptance", args.app))
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, UnicodeDecodeError) as exc:
        sys.stderr.write(f"acceptance: bad acceptance file for {args.app} ({type(exc).__name__})\n")
        return EXIT_ERROR
    report, unapproved = apply_intent(cfg, trace.report(cfg, args.app).text, approved)
    sys.stdout.write(report)
    musts = [req for req in unapproved if str(cfg.values["must_marker"]) in req]
    sys.stdout.write(f"Intent not approved: {len(unapproved)} (Must: {len(musts)})\n")
    return EXIT_UNAPPROVED if args.strict and musts else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
