from __future__ import annotations

import re
from dataclasses import dataclass

SOURCE = "devkit.toml [slice]"
FIELDS = ("Goal", "Files", "First test", "Line estimate", "Explain")
HEADING = re.compile(r"^## Slice (\d+):[ \t]*(.*)$")
FIELD = re.compile(r"^- (Goal|Files|First test|Line estimate|Explain):[ \t]*(.*)$")
NUMBER = re.compile(r"^\s*(\d+)\b")
OVERRIDE = re.compile(r"^slice-override:[ \t]*(.*)$", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    line: int
    code: str
    message: str

    def render(self, path: str) -> str:
        return f"{path}:{self.line}: {self.code} {self.message}"


@dataclass(frozen=True)
class Slice:
    number: int
    start: int
    name: str
    body: tuple[tuple[int, str], ...]


def split_slices(lines: list[str]) -> list[Slice]:
    found: list[tuple[int, int, str]] = []
    for index, text in enumerate(lines, start=1):
        match = HEADING.match(text)
        if match:
            found.append((index, int(match.group(1)), match.group(2).strip()))
    result = []
    for position, (start, number, name) in enumerate(found):
        end = found[position + 1][0] - 1 if position + 1 < len(found) else len(lines)
        body = tuple((i, lines[i - 1]) for i in range(start + 1, end + 1))
        result.append(Slice(number, start, name, body))
    return result


def field_values(body: tuple[tuple[int, str], ...]) -> list[tuple[str, int, str]]:
    fields: list[tuple[str, int, str]] = []
    for index, text in body:
        match = FIELD.match(text)
        if match:
            fields.append((match.group(1), index, match.group(2).strip()))
        elif fields and text.strip() and text[:1] in " \t":
            name, first, value = fields[-1]
            fields[-1] = (name, first, f"{value} {text.strip()}".strip())
    return fields


def overridden(lines: list[str]) -> set[int]:
    numbers: set[int] = set()
    for text in lines:
        match = OVERRIDE.match(text)
        if match:
            numbers.update(int(n) for n in re.findall(r"\bslice\s+(\d+)\b", match.group(1), re.IGNORECASE))
    return numbers


def _field_findings(item: Slice, fields: list[tuple[str, int, str]]) -> list[Finding]:
    names = [n for n, _, _ in fields]
    missing = [Finding(item.start, "PL-06", f"slice {item.number} has no field {n}") for n in FIELDS if n not in names]
    if missing:
        return missing
    if names != list(FIELDS):
        return [Finding(item.start, "PL-06", f"slice {item.number} fields must be in this order: {', '.join(FIELDS)}")]
    return [Finding(i, "PL-07", f"slice {item.number} field {n} is empty") for n, i, v in fields if not v]


def _estimate_findings(item: Slice, fields: list[tuple[str, int, str]], lines: int, skip: set[int]) -> list[Finding]:
    found = next(((i, v) for n, i, v in fields if n == "Line estimate" and v), None)
    if found is None:
        return []
    index, value = found
    match = NUMBER.match(value)
    if match is None:
        return [Finding(index, "PL-08", f"slice {item.number} line estimate must start with a number: {value}")]
    if int(match.group(1)) > lines and item.number not in skip:
        return [Finding(index, "PL-09", f"Slice {item.number} estimate {match.group(1)} is over {lines} lines")]
    return []


def _id_findings(item: Slice, ids: int, pattern: str) -> list[Finding]:
    marker = re.compile(rf"(?<![\w-])(?:{pattern})(?![\w-])")
    found = sorted({m.group(0) for _, text in item.body for m in marker.finditer(text) if not OVERRIDE.match(text)})
    if len(found) > ids:
        return [Finding(item.start, "PL-10", f"slice {item.number} has {len(found)} requirement ids, over {ids}")]
    return []


def _slice_findings(item: Slice, expected: int, budget: tuple[int, int, str], skip: set[int]) -> list[Finding]:
    lines, ids, pattern = budget
    found = []
    if item.number != expected:
        found.append(Finding(item.start, "PL-04", f"slice number {item.number} must be {expected}"))
    if not item.name:
        found.append(Finding(item.start, "PL-05", f"slice {item.number} has no name"))
    fields = field_values(item.body)
    found += _field_findings(item, fields)
    found += _estimate_findings(item, fields, lines, skip)
    return found + _id_findings(item, ids, pattern)


def check_plan(text: str, lines: int, ids: int, ref_pattern: str) -> list[Finding]:
    rows = text.splitlines()
    first = rows[0] if rows else ""
    found = []
    if SOURCE not in first:
        found.append(Finding(1, "PL-01", f"first line must name {SOURCE}"))
    if not re.search(rf"(?<!\d){lines}(?!\d)", first):
        found.append(Finding(1, "PL-02", f"first line must name the lines budget {lines}"))
    slices = split_slices(rows)
    if not slices:
        return [*found, Finding(1, "PL-03", "the plan has no section '## Slice 1: <name>'")]
    skip = overridden(rows)
    for expected, item in enumerate(slices, start=1):
        found += _slice_findings(item, expected, (lines, ids, ref_pattern), skip)
    return found


def count_slices(text: str) -> int:
    return len(split_slices(text.splitlines()))
