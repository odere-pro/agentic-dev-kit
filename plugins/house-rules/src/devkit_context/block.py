from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from devkit_context.finding import FAIL, Finding

FENCE = "---"
KEYS = ("description", "tags", "timestamp")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
DESCRIPTION = re.compile(r'^"([^"\\]*)"$')
TAGS = re.compile(r"^\[([^\[\]]*)\]$")
TIMESTAMP = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")


@dataclass(frozen=True)
class BlockRules:
    kinds: frozenset[str]
    scopes: frozenset[str] = frozenset()
    features: frozenset[str] = frozenset()
    max_description: int = 200
    max_tags: int = 5
    style: Callable[[str], list[str]] | None = field(default=None, compare=False)
    path: str = ""
    feature: str | None = None


def _fence(line: str, strict: bool) -> bool:
    return line == FENCE if strict else line.strip() == FENCE


def split_block(text: str, strict: bool = True) -> tuple[list[str], str] | None:
    lines = text.split("\n")
    if not _fence(lines[0], strict):
        return None
    for end in range(1, len(lines)):
        if _fence(lines[end], strict):
            return lines[1:end], "\n".join(lines[end + 1 :])
    return None


def read_fields(head: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in head:
        key, colon, value = line.partition(":")
        if colon and key.strip():
            out.setdefault(key.strip(), value.strip())
    return out


def tag_list(value: str) -> list[str] | None:
    match = TAGS.match(value)
    if match is None:
        return None
    items = [item.strip() for item in match.group(1).split(",")]
    return None if any(not item for item in items) else items


def parse_tags(value: str) -> list[str] | None:
    items = tag_list(value)
    if items is None or value != f"[{', '.join(items)}]":
        return None
    return items


def utc_text(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(TIME_FORMAT)


def render_block(description: str, tags: list[str], timestamp: str) -> str:
    return f'{FENCE}\ndescription: "{description}"\ntags: [{", ".join(tags)}]\ntimestamp: {timestamp}\n{FENCE}\n'


def _finding(rules: BlockRules, code: str, message: str) -> Finding:
    return Finding(rules.path, code, FAIL, message)


def _spaced(rest: str) -> bool:
    return rest.startswith("\n") and rest[1:2] not in ("", "\n") and bool(rest.strip())


def shape_problems(head: list[str], rest: str, rules: BlockRules) -> list[Finding]:
    out = []
    keys = tuple(line.partition(":")[0] for line in head)
    if keys != KEYS:
        out.append(_finding(rules, "FB-02", "the keys are not description, tags and timestamp in this order"))
    if not _spaced(rest):
        out.append(_finding(rules, "FB-02", "the block is not followed by one blank line and then content"))
    return out


def description_problems(value: str, rules: BlockRules) -> list[Finding]:
    match = DESCRIPTION.match(value)
    if match is None:
        return [
            _finding(rules, "FB-03", "the description is not one line in double quotes without a quote or a backslash")
        ]
    text = match.group(1)
    out = []
    if not 1 <= len(text) <= rules.max_description:
        out.append(
            _finding(rules, "FB-03", f"the description has {len(text)} characters, not 1 to {rules.max_description}")
        )
    if not text.endswith("."):
        out.append(_finding(rules, "FB-03", "the description does not end with a period"))
    codes = rules.style(text) if rules.style and text else []
    out.extend(_finding(rules, "FB-03", f"the description fails {code}") for code in codes)
    return out


def tag_problems(value: str, rules: BlockRules) -> list[Finding]:
    tags = parse_tags(value)
    if tags is None:
        return [_finding(rules, "FB-04", "the tags line is not in the form [a, b]")]
    out = []
    if not 1 <= len(tags) <= rules.max_tags:
        out.append(_finding(rules, "FB-04", f"the block has {len(tags)} tags, not 1 to {rules.max_tags}"))
    if len(set(tags)) != len(tags):
        out.append(_finding(rules, "FB-04", "a tag occurs two times"))
    if tags[0] not in rules.kinds:
        out.append(_finding(rules, "FB-04", f"the first tag '{tags[0]}' is not a kind"))
    allowed = rules.scopes | rules.features
    out.extend(
        _finding(rules, "FB-04", f"the tag '{tag}' is not a scope or a feature")
        for tag in tags[1:]
        if tag not in allowed
    )
    if rules.feature and rules.feature not in tags[1:]:
        out.append(_finding(rules, "FB-05", f"the file is in the feature '{rules.feature}' and has no tag for it"))
    return out


def real_time(value: str) -> bool:
    if TIMESTAMP.match(value) is None:
        return False
    try:
        datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return False
    return True


def timestamp_problems(value: str, rules: BlockRules) -> list[Finding]:
    if real_time(value):
        return []
    return [_finding(rules, "FB-06", "the timestamp is not a real UTC time in the form YYYY-MM-DDTHH:MM:SSZ")]


CHECKS = {"description": description_problems, "tags": tag_problems, "timestamp": timestamp_problems}


def block_problems(head: list[str], rest: str, rules: BlockRules) -> list[Finding]:
    out = shape_problems(head, rest, rules)
    fields = read_fields(head)
    for key, check in CHECKS.items():
        if key in fields:
            out.extend(check(fields[key], rules))
    return out


def description_of(head: list[str]) -> str | None:
    match = DESCRIPTION.match(read_fields(head).get("description", ""))
    return match.group(1) if match else None
