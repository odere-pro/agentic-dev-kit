"""Check prose and source comments against Simplified Technical English (`python -m devkit_lints.ste_check FILE`).

Usage: ``ste_check FILE [--profile P] [--vocab 1,8] [--glossary G] [--format text|json]``.
Other inputs are ``--commit-msg PATH|-`` and ``--same-code OLD NEW``.
A ``.md`` file is Markdown prose. A source suffix goes to ``ste_source``, and ``--commit-msg`` goes to ``ste_commit``.
``--same-code`` exits 0 when two source versions differ in comments only.
It prints ``file:line: rule type detail`` for each finding and exits 1 when it finds one, 2 for a bad argument,
else 0. For Markdown it reads prose only: front matter, code blocks, inline code, headings and tables are skipped.
The 6 Markdown types are sentence-length, do-not-use, modal-verb, contraction, latin-abbreviation and
undefined-abbreviation. ``--vocab`` selects 1 to 3 vocabularies for the do-not-use type.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

from devkit_lints import ste_rules
from devkit_lints.ste_prose import INLINE_CODE, LINK, prose_blocks, split_sentences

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
        after = text[m.end() :]
        defined = (text[: m.start()].endswith("(") and after.startswith(")")) or after.startswith(" (")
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


MARKDOWN_PROFILE = "readme"
SOURCE_PROFILE = "code-comment"
COMMIT_PROFILE = "commit-message"
JSON_KEYS = ("path", "line", "rule", "kind", "detail")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ste_check", description=__doc__)
    ap.add_argument("file", type=Path, nargs="?", default=None)
    ap.add_argument("--commit-msg", default=None, metavar="PATH|-", help="a commit message file, or - for stdin")
    ap.add_argument("--same-code", nargs=2, type=Path, default=None, metavar=("OLD", "NEW"))
    ap.add_argument("--profile", default=None, choices=sorted(ste_rules.PROFILES))
    ap.add_argument("--vocab", default="", help="1 to 3 vocabulary numbers, for example 1,8")
    ap.add_argument("--glossary", type=Path, default=None)
    ap.add_argument("--format", default="text", choices=("text", "json"), dest="output")
    return ap


def _fail(message: str) -> int:
    print(f"ste_check: {message}", file=sys.stderr)
    return USAGE_ERROR


def _findings(args: argparse.Namespace, vocab: Mapping[str, str], glossary: Collection[str]) -> list[Finding]:
    from devkit_lints import ste_commit, ste_source

    if args.commit_msg is not None:
        raw = sys.stdin.read() if args.commit_msg == "-" else Path(args.commit_msg).read_text(encoding="utf-8")
        return ste_commit.check_message(raw, args.profile or COMMIT_PROFILE, vocab, glossary)
    suffix = args.file.suffix.lstrip(".").lower()
    if suffix in ("md", "markdown"):
        return scan(args.file.read_text(encoding="utf-8"), args.profile or MARKDOWN_PROFILE, vocab, glossary)
    if suffix not in ste_source.SUPPORTED_SUFFIXES:
        raise ValueError(f"unsupported suffix '.{suffix}' for {args.file}")
    return ste_source.check_source(args.file, suffix, args.profile or SOURCE_PROFILE, vocab, glossary)


def emit(found: list[tuple[str, Finding]], output: str) -> None:
    """Print each ``(label, finding)`` pair as a text line, or all pairs as one JSON list."""
    if output == "json":
        rows = [dict(zip(JSON_KEYS, (label, f.line, f.rule, f.kind, f.detail), strict=True)) for label, f in found]
        print(json.dumps(rows, indent=2))
        return
    for label, finding in found:
        print(finding.format(label))


def _same_code(old: Path, new: Path) -> int:
    from devkit_lints import ste_same

    suffix = new.suffix.lstrip(".").lower()
    try:
        same = ste_same.same_code(old.read_text(encoding="utf-8"), new.read_text(encoding="utf-8"), suffix)
    except (ValueError, OSError) as err:
        return _fail(str(err))
    print("same code" if same else f"code changed: {old} and {new} differ outside comments")
    return 0 if same else 1


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as err:
        return int(err.code or 0)
    inputs = [value for value in (args.file, args.commit_msg, args.same_code) if value is not None]
    if len(inputs) != 1:
        return _fail("give one input: a file, --commit-msg or --same-code")
    if args.same_code is not None:
        return _same_code(*args.same_code)
    try:
        numbers = ste_rules.parse_numbers(args.vocab) if args.vocab else ()
        vocab = ste_rules.load_vocabulary(numbers)
        glossary = _glossary_terms(args.glossary) if args.glossary else frozenset()
        findings = _findings(args, vocab, glossary)
    except (ValueError, OSError) as err:
        return _fail(str(err))
    label = str(args.file or f"commit-msg:{args.commit_msg}")
    emit([(label, f) for f in findings], args.output)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
