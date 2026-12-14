from __future__ import annotations

import re

from devkit_config.yaml_subset import YamlError, load
from devkit_context.block import read_fields, split_block, tag_list

FRONT_KEYS = ("description", "tags", "timestamp")
SECTIONS = ("## Why", "## How")
BOTTOM = "**Bottom line:**"
TODO_BOTTOM = re.compile(r"^\*\*Bottom line:\*\* (\d+) open items?\. Remove an item when it is done\.$")
TODO_HEAD = "| Item | Why it is open | Who decides |"
SEPARATOR = re.compile(r"^\|(\s*:?-+:?\s*\|)+$")


def _value(key: str, value: str) -> object:
    if key == "tags":
        return tag_list(value)
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'" else value


def front_matter(lines: list[str], strict: bool = False) -> tuple[dict[str, object] | None, list[str]]:
    split = split_block("\n".join(lines), strict)
    if split is None:
        return None, lines
    head, rest = split
    data = {key: _value(key, value) for key, value in read_fields(head).items()}
    if any(data.get(key) in (None, "", []) for key in FRONT_KEYS):
        data = {**data, **_yaml_fields(head)}
    return data, rest.split("\n")


def _yaml_fields(head: list[str]) -> dict[str, object]:
    try:
        loaded = load("\n".join(head), source="front matter", ambiguous="text")
    except YamlError:
        return {}
    return {str(k): v for k, v in loaded.items() if v not in (None, "", [])} if isinstance(loaded, dict) else {}


def front_problems(lines: list[str], kind: str | None = None) -> tuple[list[str], list[str]]:
    data, body = front_matter(lines, strict=kind is not None)
    if data is None:
        return ["no front matter"], body
    missing = [key for key in FRONT_KEYS if data.get(key) in (None, "", [])]
    out = [f"front matter has no {key}" for key in missing]
    tags = data.get("tags")
    if kind and isinstance(tags, list) and tags and tags[0] != kind:
        out.append(f"the first tag is not the kind {kind}")
    return out, body


def first_heading(body: list[str]) -> str | None:
    return next((line.strip() for line in body if line.startswith("# ")), None)


def agents_problems(text: str, name: str | None, kind: str | None = None) -> list[str]:
    out, body = front_problems(text.splitlines(), kind)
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


def todo_heading_problem(heading: str | None, name: str | None) -> str | None:
    if name is not None:
        return None if heading == f"# TODO: {name}" else f"the first heading is not '# TODO: {name}'"
    if heading is None or not heading.startswith("# TODO: ") or not heading[len("# TODO: ") :].strip():
        return "the first heading is not '# TODO: <name>'"
    return None


def todo_problems(text: str, name: str | None, kind: str | None = None) -> tuple[list[str], str | None]:
    out, body = front_problems(text.splitlines(), kind)
    heading = todo_heading_problem(first_heading(body), name)
    if heading:
        out.append(heading)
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
