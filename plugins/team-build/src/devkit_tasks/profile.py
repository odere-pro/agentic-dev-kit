from __future__ import annotations

import re
from dataclasses import dataclass

from devkit_tasks.tasks import ONE_SPAN, RULE, TaskError, split_cells

HEADING = re.compile(r"^##\s+(.+?)\s*$")
FENCE = "```"


@dataclass(frozen=True)
class Table:
    section: str
    column: str


LANE = Table("Lanes", "gate command")
GATE = Table("Gates", "command")
PROOF = Table("Red lines", "proof command")
LOG = "Log command"


def section(text: str, name: str) -> list[str]:
    lines, inside = [], False
    for line in text.splitlines():
        heading = HEADING.match(line)
        if heading:
            inside = heading.group(1).lower() == name.lower()
            continue
        if inside:
            lines.append(line)
    return lines


def _clean(cell: str) -> str:
    return cell.strip().replace("\\|", "|")


def _rows(lines: list[str]) -> list[tuple[str, ...]]:
    rows = [tuple(_clean(c) for c in split_cells(line)) for line in lines if line.strip().startswith("|")]
    return [row for row in rows if not all(RULE.match(cell) for cell in row)]


def _span(cell: str, where: str) -> str:
    found = ONE_SPAN.fullmatch(cell)
    if not found or found.group(1).strip().startswith("<"):
        raise TaskError(f"{where} has no command in one code span")
    return found.group(1).strip()


def table_command(text: str, table: Table, key: str) -> str:
    rows = _rows(section(text, table.section))
    if not rows:
        raise TaskError(f"the profile has no table under ## {table.section}")
    header = [cell.lower() for cell in rows[0]]
    if table.column not in header:
        raise TaskError(f"## {table.section} has no column {table.column!r}")
    column = header.index(table.column)
    for row in rows[1:]:
        if row and row[0].strip("`") == key and len(row) > column:
            return _span(row[column], f"## {table.section} row {key!r}")
    raise TaskError(f"## {table.section} has no row {key!r}")


def log_command(text: str) -> str | None:
    lines = section(text, LOG)
    fences = [i for i, line in enumerate(lines) if line.strip().startswith(FENCE)]
    if len(fences) < 2:
        return None
    body = [line.strip() for line in lines[fences[0] + 1 : fences[1]] if line.strip()]
    if not body or body[0].startswith("<"):
        return None
    return " ".join(body)
