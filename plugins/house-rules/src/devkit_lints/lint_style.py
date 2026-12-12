from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import devkit_config
from devkit_lints import resolve_root, skip_set
from devkit_lints.ste_prose import INLINE_CODE, LINK, LIST_SEPARATOR, SENTENCE_END, prose_blocks, split_sentences

SKIP = {".venv", ".git", "out", "tmp", "node_modules", "claude-evals", ".pytest_cache"}
MAX_WORDS = 25
MAX_SENTENCES = 6
VAGUE = re.compile(
    r"\b(just|simply|very|really|basically|actually|obviously|robust|seamless(ly)?|leverag\w*|utili[sz]\w*|"
    r"cutting-edge|state-of-the-art|facilitat\w*)\b",
    re.I,
)
PASSIVE_BY = re.compile(r"\b(is|are|was|were|be|been|being)\s+\w+(ed|en)\s+by\b", re.I)
OFF = "<!-- lint-style: off "
DEFAULT_PROFILE = "design-proposal"
STE_RULES = {
    "modal-verb": "ST-05",
    "contraction": "ST-06",
    "latin-abbreviation": "ST-07",
    "undefined-abbreviation": "ST-08",
    "do-not-use": "ST-09",
}
LEVEL_ONE = frozenset({"modal-verb", "contraction", "latin-abbreviation", "undefined-abbreviation"})
LEVEL_TWO = LEVEL_ONE | {"do-not-use"}


@dataclass(frozen=True)
class Problem:
    rule: str
    where: str
    detail: str

    def __str__(self) -> str:
        return f"{self.where}: {self.rule} {self.detail}"


def md_files(root: Path) -> list[Path]:
    skip = skip_set(root, SKIP)
    return sorted(p for p in root.rglob("*.md") if not skip & set(p.relative_to(root).parts))


def _clean(text: str) -> str:
    return LINK.sub(r"\1", INLINE_CODE.sub("CODE", text)).replace("**", "")


def ste_problems(
    text: str, rel: str, level: int, vocab: tuple[int, ...], glossary: tuple[str, ...] = ()
) -> list[Problem]:
    from devkit_lints import ste_check, ste_rules

    kinds = LEVEL_TWO if level >= 2 else LEVEL_ONE
    words = ste_rules.load_vocabulary(vocab) if level >= 2 else {}
    found = ste_check.scan(text, DEFAULT_PROFILE, vocab=words, glossary=glossary, kinds=kinds)
    return [Problem(STE_RULES[f.kind], f"{rel}:{f.line}", f.detail) for f in found]


def check_text(
    text: str, rel: str, level: int = 0, vocab: tuple[int, ...] = (), glossary: tuple[str, ...] = ()
) -> list[Problem]:
    if OFF in text:
        return []
    out: list[Problem] = []
    for line, block, _ in prose_blocks(text):
        clean = _clean(block)
        sentences = [s for s in SENTENCE_END.split(LIST_SEPARATOR.sub(" ", clean)) if s.strip()]
        pieces = split_sentences(clean)
        where = f"{rel}:{line}"
        if len(sentences) > MAX_SENTENCES:
            out.append(Problem("ST-02", where, f"paragraph has {len(sentences)} sentences (max {MAX_SENTENCES})"))
        for s in pieces:
            words = len(s.split())
            if words > MAX_WORDS:
                out.append(Problem("ST-01", where, f"sentence has {words} words (max {MAX_WORDS}): {s[:60]}..."))
        for m in VAGUE.finditer(clean):
            out.append(Problem("ST-03", where, f"vague or inflated word '{m.group()}'"))
        for m in PASSIVE_BY.finditer(clean):
            out.append(Problem("ST-04", where, f"passive voice '{m.group()}': name who does it"))
    if level >= 1:
        out.extend(ste_problems(text, rel, level, vocab, glossary))
    return sorted(out, key=lambda p: int(p.where.rsplit(":", 1)[1]))


def ste_settings(root: Path) -> tuple[int, tuple[int, ...]]:
    from devkit_lints import ste_rules

    table: dict[str, Any] = devkit_config.table(root, "lints", {"ste_level": 0, "ste_vocab": []})
    level, vocab = table["ste_level"], table["ste_vocab"]
    if isinstance(level, bool) or level not in (0, 1, 2):
        raise ValueError(f"[lints] ste_level must be 0, 1 or 2, got {level!r}")
    if not isinstance(vocab, list) or not all(isinstance(n, int) for n in vocab):
        raise ValueError("[lints] ste_vocab must be a list of vocabulary numbers")
    try:
        if vocab:
            ste_rules.parse_numbers(",".join(str(n) for n in vocab))
    except ValueError as err:
        raise ValueError(f"[lints] ste_vocab: {err}") from err
    return level, tuple(vocab)


def ste_glossary(root: Path) -> tuple[str, ...]:
    table: dict[str, Any] = devkit_config.table(root, "lints", {"ste_glossary": []})
    terms = table["ste_glossary"]
    if not isinstance(terms, list) or not all(isinstance(t, str) for t in terms):
        raise ValueError("[lints] ste_glossary must be a list of abbreviations")
    return tuple(terms)


def lint(root: Path) -> list[Problem]:
    level, vocab = ste_settings(root)
    glossary = ste_glossary(root)
    return [
        p
        for f in md_files(root)
        for p in check_text(f.read_text(encoding="utf-8"), str(f.relative_to(root)), level, vocab, glossary)
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Mechanical Simplified Technical English checks for Markdown.")
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        problems = lint(root)
    except ValueError as err:
        print(f"lint-style: {err}", file=sys.stderr)
        return 2
    if not args.summary:
        for p in problems:
            print(p)
    by_rule: dict[str, int] = {}
    for p in problems:
        by_rule[p.rule] = by_rule.get(p.rule, 0) + 1
    print(f"lint-style: {len(problems)} problems {by_rule} in {len(md_files(root))} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
