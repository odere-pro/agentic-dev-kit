"""No case-study words in plugins/ and docs/ (`python -m devkit_lints.lint_general`).

The plugins are public and general. Words from the project that first used them stay out.
The folders `out/` and `docs/delivery/` are skipped.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from devkit_lints import resolve_root

SCAN_DIRS = ("plugins", "docs")
SKIP_PARTS = {"out", ".venv", "__pycache__", "node_modules", ".git"}
SKIP_PREFIXES = (("docs", "delivery"),)
WORDS = (
    "referral" + "-check",
    "ticket" + "-radar",
    "ref" + "check",
    "case" + "shared",
    "c" + "gm",
    "Ac" + "me",
    "re" + "hearsal",
)
WORD_RE = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(w) for w in WORDS) + r")(?![A-Za-z0-9])", re.IGNORECASE)
ID_RE = re.compile(r"(?<![A-Za-z0-9])([RT]-M\d+)(?![A-Za-z0-9])")


def _skipped(rel: tuple[str, ...]) -> bool:
    if SKIP_PARTS & set(rel):
        return True
    return any(rel[: len(prefix)] == prefix for prefix in SKIP_PREFIXES)


def _files(root: Path) -> list[Path]:
    found: list[Path] = []
    for name in SCAN_DIRS:
        base = root / name
        if base.is_dir():
            found.extend(p for p in base.rglob("*") if p.is_file() and not _skipped(p.relative_to(root).parts))
    return sorted(found)


def _hits(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        matches = [(m.start(), m.group(1).lower()) for m in WORD_RE.finditer(line)]
        matches += [(m.start(), m.group(1)) for m in ID_RE.finditer(line)]
        found.extend((number, word) for _, word in sorted(matches))
    return found


def scan(root: Path) -> list[tuple[str, int, str]]:
    found: list[tuple[str, int, str]] = []
    for path in _files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root).as_posix()
        found.extend((rel, number, word) for number, word in _hits(text))
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    hits = scan(root)
    for rel, line, word in hits:
        print(f"{rel}:{line}: case-study word '{word}'; use a general term")
    print(f"lint-general: {len(hits)} hits")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
