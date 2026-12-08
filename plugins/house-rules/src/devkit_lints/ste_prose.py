"""Prose blocks and sentences of a Markdown text. Standard library only, so ``ste_check`` runs outside this repo."""

from __future__ import annotations

import re
from typing import NamedTuple

INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(*])")
LIST_SEPARATOR = re.compile(r"\s+·\s+")
NUMBERED = re.compile(r"^\d+\.\s")


class Block(NamedTuple):
    line: int
    text: str
    step: bool


def prose_blocks(text: str) -> list[Block]:
    """Paragraphs of prose with their first line number. Bullets count as one-paragraph blocks each."""
    blocks: list[Block] = []
    in_fence = in_front = False
    current: list[str] = []
    start = 0
    step = False
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if n == 1 and line == "---":
            in_front = True
            continue
        if in_front:
            in_front = line != "---"
            continue
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        skip = in_fence or not line or line.startswith(("|", "#", ">", "<!--", "<")) or line.startswith("- [")
        new_item = bool(re.match(r"^([-*]|\d+\.)\s", line))
        if (skip or new_item) and current:
            blocks.append(Block(start, " ".join(current), step))
            current = []
        if skip:
            continue
        if not current:
            start = n
            step = bool(NUMBERED.match(line))
        current.append(re.sub(r"^([-*]|\d+\.)\s+", "", line))
    if current:
        blocks.append(Block(start, " ".join(current), step))
    return blocks


def split_sentences(clean: str) -> list[str]:
    """Sentences of one cleaned block. A middle-dot list counts as separate pieces."""
    return [p for item in LIST_SEPARATOR.split(clean) for p in SENTENCE_END.split(item) if p.strip()]
