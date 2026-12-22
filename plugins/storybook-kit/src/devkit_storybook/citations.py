from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

CITE = re.compile(r"\[([A-Z][A-Z0-9]*-\d+(?:\s*,\s*[A-Z][A-Z0-9]*-\d+)*)\]")
FENCE = re.compile(r"\s*(`{3,}|~{3,})")
HEADING = re.compile(r"(#{1,6})\s+(.*?)\s*#*\s*$")
SEPARATOR = re.compile(r"\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$")
ITEM = re.compile(r"\s*- ")
OTHER_ITEM = re.compile(r"\s*(?:[*+]|\d+[.)]) ")
READ_NEXT = "read next"


@dataclass(frozen=True)
class Claim:
    line: int
    text: str
    cites: tuple[str, ...]


def cites(text: str) -> tuple[str, ...]:
    return tuple(part.strip() for found in CITE.finditer(text) for part in found.group(1).split(","))


def _body(text: str) -> Iterator[tuple[int, str]]:
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        start = next((n for n, row in enumerate(lines[1:], start=2) if row.strip() == "---"), 0)
    fence = ""
    for number, row in enumerate(lines[start:], start=start + 1):
        mark = FENCE.match(row)
        if fence:
            if mark and mark.group(1).startswith(fence):
                fence = ""
            yield number, ""
        elif mark:
            fence = mark.group(1)
            yield number, ""
        else:
            yield number, row


def prose(text: str) -> list[tuple[int, str]]:
    return list(_body(text))


def _checked(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    skipping = 0
    for number, row in prose(text):
        heading = HEADING.match(row)
        if heading:
            depth = len(heading.group(1))
            if skipping and depth <= skipping:
                skipping = 0
            if heading.group(2).lower() == READ_NEXT:
                skipping = depth
        out.append((number, "" if skipping or heading else row))
    return out


def _items(rows: list[tuple[int, str]]) -> Iterator[Claim]:
    start, parts = 0, [""]
    for number, row in [*rows, (0, "")]:
        ends = not row.strip() or ITEM.match(row) or OTHER_ITEM.match(row) or row.lstrip().startswith("|")
        if start and ends:
            text = " ".join(parts)
            yield Claim(start, text, cites(text))
            start = 0
        if ITEM.match(row):
            start, parts = number, [row.strip()]
        elif start:
            parts.append(row.strip())


def _table_rows(rows: list[tuple[int, str]]) -> Iterator[Claim]:
    inside = False
    for (_, before), (number, row) in zip([(0, ""), *rows], rows, strict=False):
        if not row.lstrip().startswith("|"):
            inside = False
        elif inside:
            yield Claim(number, row.strip(), cites(row))
        elif SEPARATOR.match(row) and before.lstrip().startswith("|"):
            inside = True


def claims(text: str) -> list[Claim]:
    rows = _checked(text)
    return sorted([*_items(rows), *_table_rows(rows)], key=lambda claim: claim.line)
