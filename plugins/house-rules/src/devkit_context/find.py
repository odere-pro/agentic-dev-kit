from __future__ import annotations

from dataclasses import dataclass

from devkit_context.index import RECORD_KINDS, Entry
from devkit_lints.lint_frontmatter import glob_regex

DESCRIPTION_RANK = 3
TITLE_RANK = 2
HEADING_RANK = 1
DEFAULT_LIMIT = 10


@dataclass(frozen=True)
class Query:
    kinds: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    path: str | None = None
    text: str = ""
    body: bool = False
    records: bool = False


@dataclass(frozen=True)
class Hit:
    entry: Entry
    rank: int
    body_matches: int | None = None

    def as_dict(self) -> dict[str, object]:
        out = {**self.entry.as_dict(), "rank": self.rank}
        return out if self.body_matches is None else {**out, "body_matches": self.body_matches}


def _terms(text: str) -> list[str]:
    return [term.lower() for term in text.split() if term]


def term_rank(entry: Entry, term: str) -> int:
    if term in entry.description.lower():
        return DESCRIPTION_RANK
    if term in entry.title.lower() or term in entry.bottom_line.lower():
        return TITLE_RANK
    return HEADING_RANK if any(term in h.lower() for h in entry.headings) else 0


def _kept(entry: Entry, query: Query) -> bool:
    if query.kinds and entry.kind not in query.kinds:
        return False
    if entry.is_record and not query.records and not RECORD_KINDS & set(query.kinds):
        return False
    if any(tag not in entry.tags for tag in query.tags):
        return False
    return query.path is None or glob_regex(query.path).match(entry.path) is not None


def _hit(entry: Entry, terms: list[str], body: bool) -> Hit | None:
    text = entry.body.lower()
    rank = 0
    for term in terms:
        found = term_rank(entry, term)
        if not found and not (body and term in text):
            return None
        rank += found
    return Hit(entry, rank, sum(text.count(t) for t in terms) if body else None)


def find(entries: list[Entry], query: Query) -> list[Hit]:
    terms = _terms(query.text)
    hits = [h for e in entries if _kept(e, query) and (h := _hit(e, terms, query.body)) is not None]
    return sorted(hits, key=lambda h: (-h.rank, h.entry.path))


def cut(hits: list[Hit], limit: int) -> tuple[list[Hit], int]:
    return hits[:limit], max(0, len(hits) - limit)
