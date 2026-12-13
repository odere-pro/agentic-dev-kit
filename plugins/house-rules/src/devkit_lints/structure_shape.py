from __future__ import annotations

import re

from devkit_config.yaml_subset import YamlError, load

FRONT_KEYS = ("description", "tags", "timestamp")
SECTIONS = ("## Why", "## How")
BOTTOM = "**Bottom line:**"
TODO_BOTTOM = re.compile(r"^\*\*Bottom line:\*\* (\d+) open items?\. Remove an item when it is done\.$")
TODO_HEAD = "| Item | Why it is open | Who decides |"
SEPARATOR = re.compile(r"^\|(\s*:?-+:?\s*\|)+$")


def front_matter(lines: list[str]) -> tuple[dict[str, object] | None, list[str]]:
    if not lines or lines[0].strip() != "---":
        return None, lines
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            try:
                data = load("\n".join(lines[1:end]), source="front matter", ambiguous="text")
            except YamlError:
                return None, lines[end + 1 :]
            return (data if isinstance(data, dict) else {}), lines[end + 1 :]
    return None, lines


def front_problems(lines: list[str]) -> tuple[list[str], list[str]]:
    data, body = front_matter(lines)
    if data is None:
        return ["no front matter"], body
    missing = [key for key in FRONT_KEYS if data.get(key) in (None, "", [])]
    return [f"front matter has no {key}" for key in missing], body


def first_heading(body: list[str]) -> str | None:
    return next((line.strip() for line in body if line.startswith("# ")), None)


def agents_problems(text: str, name: str | None) -> list[str]:
    out, body = front_problems(text.splitlines())
    heading = first_heading(body)
    if name is not None and heading != f"# {name}":
        out.append(f"the first heading is not '# {name}'")
    if name is None and heading is None:
        out.append("no heading")
    if not any(line.startswith(BOTTOM) for line in body):
        out.append(f"no line that starts with {BOTTOM}")
    out.extend(f"no heading {section}" for section in SECTIONS if section not in (line.strip() for line in body))
    return out


def table_rows(body: list[str]) -> list[list[str]] | None:
    stripped = [line.strip() for line in body]
    if TODO_HEAD not in stripped:
        return None
    start = stripped.index(TODO_HEAD) + 1
    if start < len(stripped) and SEPARATOR.match(stripped[start]):
        start += 1
    rows = []
    for line in stripped[start:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def todo_count(body: list[str]) -> int | None:
    for line in body:
        match = TODO_BOTTOM.match(line.strip())
        if match:
            return int(match.group(1))
    return None


def row_problems(rows: list[list[str]]) -> list[str]:
    out = []
    for index, row in enumerate(rows, start=1):
        if len(row) != 3:
            out.append(f"table row {index} has {len(row)} cells, not 3")
        elif not row[2]:
            out.append(f"table row {index} has no value under Who decides")
    return out


def todo_problems(text: str, name: str) -> tuple[list[str], str | None]:
    out, body = front_problems(text.splitlines())
    if first_heading(body) != f"# TODO: {name}":
        out.append(f"the first heading is not '# TODO: {name}'")
    count = todo_count(body)
    if count is None:
        out.append(f"no line '{BOTTOM} N open items. Remove an item when it is done.'")
    rows = table_rows(body)
    if rows is None and count != 0:
        out.append(f"no table head {TODO_HEAD}")
        return out, None
    rows = rows or []
    out.extend(row_problems(rows))
    mismatch = None
    if count is not None and count != len(rows):
        mismatch = f"the bottom line says {count} open items, the table has {len(rows)}"
    return out, mismatch
