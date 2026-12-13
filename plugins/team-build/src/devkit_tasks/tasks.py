from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass

OPEN = "open"
DONE = "done"
STATUSES = (OPEN, DONE)
REQUIRED = ("id", "title", "acceptance commands", "status")
ONE_SPAN = re.compile(r"`([^`]+)`")
PIPE = re.compile(r"(?<!\\)\|")
RULE = re.compile(r"^:?-{3,}:?$")
UNIT = "\x1f"


class TaskError(ValueError):
    pass


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    commands: tuple[str, ...]
    status: str
    line: int
    status_col: int
    digest: str


@dataclass(frozen=True)
class Row:
    line: int
    cells: tuple[str, ...]


def split_cells(line: str) -> tuple[str, ...]:
    body = line.strip()[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return tuple(PIPE.split(body))


def _clean(cell: str) -> str:
    return cell.strip().replace("\\|", "|")


def _parts(cell: str) -> Iterator[str]:
    start, inside = 0, False
    for index, char in enumerate(cell):
        if char == "`":
            inside = not inside
        elif char == ";" and not inside:
            yield cell[start:index]
            start = index + 1
    yield cell[start:]


def acceptance(cell: str) -> tuple[str, ...]:
    found = (ONE_SPAN.fullmatch(part.strip()) for part in _parts(cell))
    return tuple(m.group(1) for m in found if m)


def _tables(text: str) -> Iterator[tuple[Row, ...]]:
    block: list[Row] = []
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("|"):
            block.append(Row(number, split_cells(line)))
        elif block:
            yield tuple(block)
            block = []
    if block:
        yield tuple(block)


def _header(row: Row) -> dict[str, int] | None:
    names = [_clean(c).lower() for c in row.cells]
    if not all(name in names for name in REQUIRED):
        return None
    return {name: names.index(name) for name in REQUIRED}


def _is_rule(row: Row) -> bool:
    return all(RULE.match(_clean(c)) for c in row.cells)


def _task(row: Row, cols: dict[str, int], width: int) -> Task:
    cells = [_clean(c) for c in row.cells]
    name = cells[0] or "?"
    if len(cells) != width:
        raise TaskError(f"row {name} (line {row.line}): {len(cells)} cells, the header has {width}")
    task_id = cells[cols["id"]]
    if not task_id:
        raise TaskError(f"row at line {row.line}: empty id")
    status = cells[cols["status"]].lower()
    if status not in STATUSES:
        raise TaskError(f"row {task_id} (line {row.line}): status {status!r} is not open or done")
    kept = [c for i, c in enumerate(cells) if i != cols["status"]]
    return Task(
        id=task_id,
        title=cells[cols["title"]],
        commands=acceptance(cells[cols["acceptance commands"]]),
        status=status,
        line=row.line,
        status_col=cols["status"],
        digest=hashlib.sha256(UNIT.join(kept).encode("utf-8")).hexdigest(),
    )


def parse(text: str) -> tuple[Task, ...]:
    tasks: list[Task] = []
    seen: set[str] = set()
    for table in _tables(text):
        cols = _header(table[0])
        if cols is None:
            continue
        for row in table[1:]:
            if _is_rule(row):
                continue
            task = _task(row, cols, len(table[0].cells))
            if task.id in seen:
                raise TaskError(f"row {task.id} (line {row.line}): the id is in the file twice")
            seen.add(task.id)
            tasks.append(task)
    return tuple(tasks)


def _rewrite(line: str, col: int, status: str) -> str:
    stripped = line.strip()
    cells = list(split_cells(stripped))
    cells[col] = f" {status} "
    indent = line[: len(line) - len(line.lstrip())]
    ending = line[len(line.rstrip("\r\n")) :]
    tail = "|" if stripped.endswith("|") else ""
    return f"{indent}|{'|'.join(cells)}{tail}{ending}"


def set_status(text: str, task_id: str, status: str) -> str:
    match = [t for t in parse(text) if t.id == task_id]
    if not match:
        raise TaskError(f"unknown task id {task_id!r}")
    lines = text.splitlines(keepends=True)
    index = match[0].line - 1
    new = [*lines[:index], _rewrite(lines[index], match[0].status_col, status), *lines[index + 1 :]]
    return "".join(new)
