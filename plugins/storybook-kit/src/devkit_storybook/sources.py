from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from devkit_storybook.citations import cites, claims, prose
from devkit_storybook.files import BadInput, folder, plural, rel
from devkit_storybook.record import PLUGIN, SOURCES, load_toml

STATUSES = ("stable", "preview", "experimental", "deprecated", "removed", "community")
HOWS = ("read", "run")
ID = re.compile(r"[A-Z][A-Z0-9]*-\d+")
URL = re.compile(r"https://[^\s/]+\S*")
HOLDS = re.compile(r"(?:@?[A-Za-z][\w./-]*[ @]v?)?\d\S*(?: .*)?")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
SHOWN = 60
MAX_AGE = 180


@dataclass(frozen=True)
class Problem:
    code: str
    where: str
    line: int
    text: str

    def __str__(self) -> str:
        place = f"{self.where}:{self.line}" if self.line else self.where
        return f"{self.code} {place}: {self.text}"


def day(value: object) -> date | None:
    if not isinstance(value, str) or not DAY.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _today(value: str) -> date:
    found = day(value)
    if found is None:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD")
    return found


def _text(pattern: re.Pattern[str], value: object) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _key_problems(entry: dict[str, Any]) -> Iterator[str]:
    if not _text(ID, entry.get("id")):
        yield "id must look like SB-101"
    if not _text(URL, entry.get("url")):
        yield "url must be an https address"
    if not _text(HOLDS, entry.get("holds")):
        yield "holds must start with a digit, or a package name and a digit"
    if day(entry.get("read")) is None:
        yield "read must be a date as YYYY-MM-DD"
    if entry.get("status") not in STATUSES:
        yield f"status must be one of {', '.join(STATUSES)}"
    if entry.get("how") not in HOWS:
        yield f"how must be one of {', '.join(HOWS)}"


def _record_problems(record: object) -> Iterator[str]:
    table = record if isinstance(record, dict) else {}
    if not _text(re.compile(r"\d+\.\d+\.\d+\S*"), table.get("storybook")):
        yield "storybook must be a version such as 11.0.8"
    if day(table.get("read")) is None:
        yield "read must be a date as YYYY-MM-DD"
    if not _text(URL, table.get("docs")):
        yield "docs must be an https address"


def _name(entry: dict[str, Any], index: int) -> str:
    return str(entry.get("id") or f"source {index}")


def _file_problems(data: dict[str, Any], entries: list[dict[str, Any]]) -> Iterator[Problem]:
    for text in _record_problems(data.get("record")):
        yield Problem("SC-03", "record", 0, text)
    for index, entry in enumerate(entries, start=1):
        for text in _key_problems(entry):
            yield Problem("SC-03", _name(entry, index), 0, text)
    for name, count in Counter(str(entry.get("id")) for entry in entries if entry.get("id")).items():
        if count > 1:
            yield Problem("SC-05", name, 0, f"{count} sources have this id")


def _reference_problems(where: str, text: str, known: set[str]) -> Iterator[Problem]:
    for claim in claims(text):
        if not claim.cites:
            yield Problem("SC-01", where, claim.line, f"no cite: {claim.text[:SHOWN]}")
    for number, row in prose(text):
        for name in cites(row):
            if name not in known:
                yield Problem("SC-02", where, number, f"{name} is not in {SOURCES.name}")


def _old(entries: list[dict[str, Any]], today: date, limit: int) -> Iterator[Problem]:
    for index, entry in enumerate(entries, start=1):
        read = day(entry.get("read"))
        if read and (today - read).days > limit:
            age = (today - read).days
            yield Problem("SC-06", _name(entry, index), 0, f"read {age} days ago, the limit is {limit}: read it again")


def references(plugin: Path) -> list[Path]:
    homes = [plugin / "references", *plugin.glob("skills/*/references")]
    return sorted({path for home in homes for path in home.rglob("*.md")})


def _entries(data: dict[str, Any]) -> list[dict[str, Any]]:
    found = data.get("source", [])
    if not isinstance(found, list) or any(not isinstance(entry, dict) for entry in found):
        raise BadInput(f"{SOURCES.name} must hold [[source]] tables")
    return found


def check(plugin: Path, today: date | None, limit: int) -> tuple[list[Problem], int, int]:
    data = load_toml(plugin / SOURCES)
    entries = _entries(data)
    known = {str(entry["id"]) for entry in entries if entry.get("id")}
    found = list(_file_problems(data, entries))
    texts = {rel(plugin, path): path.read_text(encoding="utf-8") for path in references(plugin)}
    used = {name for text in texts.values() for _, row in prose(text) for name in cites(row)}
    for where, text in texts.items():
        found += _reference_problems(where, text, known)
    found += [Problem("SC-04", name, 0, "no reference cites this source") for name in known - used]
    found += _old(entries, today, limit) if today else []
    return sorted(set(found), key=lambda p: (p.code, p.where, p.line, p.text)), len(entries), len(texts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that each statement of the references cites a known source.")
    parser.add_argument("--root", type=Path, default=PLUGIN, help="the plugin folder")
    parser.add_argument("--today", type=_today, default=None, help="YYYY-MM-DD, turns the age check on")
    parser.add_argument("--max-age", type=int, default=MAX_AGE, help="days")
    args = parser.parse_args(argv)
    try:
        found, sources, texts = check(folder(args.root), args.today, args.max_age)
    except (BadInput, UnicodeDecodeError) as exc:
        print(f"sources: {exc}", file=sys.stderr)
        return 2
    for problem in found:
        print(problem)
    print(f"sources: {plural(len(found), 'finding')} in {plural(sources, 'source')} and {plural(texts, 'reference')}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
