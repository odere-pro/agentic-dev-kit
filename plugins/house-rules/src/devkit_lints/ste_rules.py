"""Profiles, patterns and the vocabulary parser for ``ste_check``.

Rules: `SD-1.6`, `SD-1.9`, `SD-1.11`, `SD-3.7`, `SD-4.1`, `SD-4.3`, `SD-10.7` and `SD-10.10`.
"""

from __future__ import annotations

import re
from pathlib import Path

PACKAGED_REFERENCES = Path(__file__).parent / "ste_references"
SOURCE_REFERENCES = Path(__file__).parents[2] / "skills/ste/references"


def references_dir(packaged: Path, source: Path) -> Path:
    """The vocabulary folder: the copy inside an installed wheel, else the plugin folder next to the source."""
    return packaged if packaged.is_dir() else source


REFERENCES = references_dir(PACKAGED_REFERENCES, SOURCE_REFERENCES)
STEP_LIMIT = 20
MAX_VOCABULARIES = 3
VOCABULARY_COUNT = 8
PROFILES: dict[str, int] = {
    "design-proposal": 25,
    "adr": 25,
    "readme": 25,
    "runbook": 20,
    "how-to-guide": 20,
    "api-reference": 25,
    "incident-report": 25,
    "commit-message": 25,
    "pull-request": 25,
    "error-message": 20,
    "ui-text": 20,
    "code-comment": 25,
    "ticket": 25,
    "agent-instruction": 20,
}
RULES = {
    "sentence-length": "SD-4.1",
    "do-not-use": "SD-1.6",
    "modal-verb": "SD-3.7",
    "contraction": "SD-4.3",
    "latin-abbreviation": "SD-1.11",
    "undefined-abbreviation": "SD-1.9",
    "todo-owner": "SD-10.10",
    "commit-message": "SD-10.7",
}
MODAL = re.compile(r"\b(should|may|might|could|would|shall|need to)\b", re.I)
CONTRACTION = re.compile(r"\b\w+(n't|'ll|'re|'ve|'m|'d)\b|\b(it|that|there|here|what|let|who)'s\b", re.I)
LATIN = re.compile(r"\b(e\.g|i\.e|etc|vs|cf|viz)\b\.?|\bet al\b\.?", re.I)
ABBREVIATION = re.compile(r"\b[A-Z]{2,6}\b(?!\.\w|-\d)")
KNOWN_ABBREVIATIONS = frozenset(
    {
        "AGENTS",
        "AI",
        "API",
        "CLAUDE",
        "CI",
        "CD",
        "CLI",
        "CPU",
        "CSS",
        "CSV",
        "DNS",
        "FIXME",
        "HEAD",
        "HACK",
        "HTML",
        "HTTP",
        "HTTPS",
        "ID",
        "IDE",
        "IP",
        "JSON",
        "NOTE",
        "OS",
        "PDF",
        "PR",
        "RAM",
        "README",
        "REST",
        "SHA",
        "SDK",
        "SKILL",
        "SQL",
        "SSH",
        "TLS",
        "TODO",
        "UI",
        "URL",
        "UTC",
        "UUID",
        "XML",
        "XXX",
        "YAML",
    }
)
DO_NOT_USE_HEADER = "do not use"
EMPTY_CELLS = {"", "-", "\u2014", "\u2013"}
CELL_NOISE = re.compile(r"[`*\"“”]")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _alternatives(cell: str) -> list[str]:
    """Plain words of one "Do not use" cell. Entries with a qualifier in parentheses apply in some cases only."""
    words = []
    for raw in CELL_NOISE.sub("", cell).split(","):
        word = raw.strip().lower()
        if word in EMPTY_CELLS or "(" in word or len(word) < 2:
            continue
        words.append(word)
    return words


def _table_entries(text: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    column = -1
    for line in text.splitlines():
        if not line.startswith("|"):
            column = -1
            continue
        cells = _cells(line)
        lowered = [c.lower() for c in cells]
        if DO_NOT_USE_HEADER in lowered:
            column = lowered.index(DO_NOT_USE_HEADER)
        elif column >= 0 and len(cells) > column:
            term = CELL_NOISE.sub("", cells[0]).strip()
            for word in _alternatives(cells[column]):
                entries.setdefault(word, term)
    return entries


def vocabulary_file(number: int, folder: Path = REFERENCES) -> Path:
    matches = sorted(folder.glob(f"vocabulary-{number}-*.md"))
    if not matches:
        raise ValueError(f"no vocabulary file for number {number} in {folder}")
    return matches[0]


def load_vocabulary(numbers: tuple[int, ...], folder: Path = REFERENCES) -> dict[str, str]:
    """Map each unqualified "Do not use" word of the selected vocabularies to its approved term."""
    merged: dict[str, str] = {}
    for number in numbers:
        text = vocabulary_file(number, folder).read_text(encoding="utf-8")
        for word, term in _table_entries(text).items():
            merged.setdefault(word, term)
    return merged


def parse_numbers(value: str) -> tuple[int, ...]:
    """Parse ``1,8`` into vocabulary numbers. Raise ``ValueError`` for a bad count, value or range."""
    try:
        numbers = tuple(int(part) for part in value.split(","))
    except ValueError as err:
        raise ValueError(f"vocabulary numbers must be integers: {value!r}") from err
    if not 1 <= len(numbers) <= MAX_VOCABULARIES:
        raise ValueError(f"use 1 to {MAX_VOCABULARIES} vocabularies, got {len(numbers)}")
    bad = [n for n in numbers if not 1 <= n <= VOCABULARY_COUNT]
    if bad:
        raise ValueError(f"vocabulary numbers run from 1 to {VOCABULARY_COUNT}, got {bad}")
    return numbers
