"""Check Markdown prose against Simplified Technical English (`python -m devkit_lints.ste_check FILE --profile P`).

Usage: ``ste_check FILE --profile P [--vocab 1,8] [--glossary G]``. It prints ``file:line: rule type detail`` for each
finding and exits 1 when it finds one, 2 for a bad argument, else 0. It reads prose only: front matter, code blocks,
inline code, headings and tables are skipped. The 6 types are sentence-length, do-not-use, modal-verb, contraction,
latin-abbreviation and undefined-abbreviation. ``--vocab`` selects 1 to 3 vocabularies for the do-not-use type.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

from devkit_lints import ste_rules
from devkit_lints.lint_style import INLINE_CODE, LINK, prose_blocks, split_sentences

ALL_KINDS = frozenset(ste_rules.RULES)
USAGE_ERROR = 2


@dataclass(frozen=True)
class Finding:
    line: int
    kind: str
    detail: str

    @property
    def rule(self) -> str:
        return ste_rules.RULES[self.kind]

    def format(self, path: str) -> str:
        return f"{path}:{self.line}: {self.rule} {self.kind} {self.detail}"


def _plain(text: str) -> str:
    return LINK.sub(r"\1", INLINE_CODE.sub("x", text)).replace("**", "")


def _length(line: int, text: str, limit: int) -> list[Finding]:
    out = []
    for sentence in split_sentences(text):
        words = len(sentence.split())
        if words > limit:
            out.append(Finding(line, "sentence-length", f"{words} words (max {limit}): {sentence[:50]}..."))
    return out


def _pattern(line: int, text: str, kind: str, pattern: re.Pattern[str], advice: str) -> list[Finding]:
    return [Finding(line, kind, f"'{m.group().strip()}': {advice}") for m in pattern.finditer(text)]


def _do_not_use(line: int, text: str, vocab: Mapping[str, str]) -> list[Finding]:
    out = []
    for word, term in vocab.items():
        for m in re.finditer(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text, re.I):
            out.append(Finding(line, "do-not-use", f"'{m.group()}': use '{term}'"))
    return out


def _abbreviations(line: int, text: str, known: Collection[str], seen: set[str]) -> list[Finding]:
    out = []
    for m in ste_rules.ABBREVIATION.finditer(text):
        token = m.group()
        if token in seen or token in known:
            continue
        seen.add(token)
        defined = text[: m.start()].endswith("(") or text[m.end() :].startswith(" (")
        if not defined:
            out.append(Finding(line, "undefined-abbreviation", f"'{token}': write the full term, then '({token})'"))
    return out


def scan(
    text: str,
    profile: str,
    vocab: Mapping[str, str] | None = None,
    glossary: Collection[str] = (),
    kinds: Collection[str] = ALL_KINDS,
) -> list[Finding]:
    """Findings of the selected ``kinds`` in the prose of ``text``, in line order."""
    limit = ste_rules.PROFILES[profile]
    known = ste_rules.KNOWN_ABBREVIATIONS | set(glossary)
    seen: set[str] = set()
    out: list[Finding] = []
    for line, block, step in prose_blocks(text):
        plain = _plain(block)
        found = [
            *(_length(line, plain, min(limit, ste_rules.STEP_LIMIT) if step else limit)),
            *_do_not_use(line, plain, vocab or {}),
            *_pattern(line, plain, "modal-verb", ste_rules.MODAL, "use 'must', 'can' or 'will'"),
            *_pattern(line, plain, "contraction", ste_rules.CONTRACTION, "write the full words"),
            *_pattern(line, plain, "latin-abbreviation", ste_rules.LATIN, "write the English words"),
            *_abbreviations(line, plain, known, seen),
        ]
        out.extend(f for f in found if f.kind in kinds)
    return out


def _glossary_terms(path: Path) -> frozenset[str]:
    return frozenset(ste_rules.ABBREVIATION.findall(path.read_text(encoding="utf-8")))


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ste_check", description=__doc__)
    ap.add_argument("file", type=Path)
    ap.add_argument("--profile", required=True, choices=sorted(ste_rules.PROFILES))
    ap.add_argument("--vocab", default="", help="1 to 3 vocabulary numbers, for example 1,8")
    ap.add_argument("--glossary", type=Path, default=None)
    return ap


def _fail(message: str) -> int:
    print(f"ste_check: {message}", file=sys.stderr)
    return USAGE_ERROR


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as err:
        return int(err.code or 0)
    try:
        numbers = ste_rules.parse_numbers(args.vocab) if args.vocab else ()
        vocab = ste_rules.load_vocabulary(numbers)
        glossary = _glossary_terms(args.glossary) if args.glossary else frozenset()
        text = args.file.read_text(encoding="utf-8")
    except (ValueError, OSError) as err:
        return _fail(str(err))
    findings = scan(text, args.profile, vocab, glossary)
    for finding in findings:
        print(finding.format(str(args.file)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
