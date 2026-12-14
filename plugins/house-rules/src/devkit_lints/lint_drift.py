from __future__ import annotations

import argparse
import fnmatch
import re
import sys
from pathlib import Path

from devkit_lints import resolve_root
from devkit_lints.lint_links import split_doc
from devkit_lints.lint_style import md_files
from devkit_lints.settings import ConfigError, typed_table

FILE = r"[\w./@-]+\.\w+"
WORD_CITE = re.compile(rf"`({FILE})`,? lines? (\d+)", re.IGNORECASE)
COLON_CITE = re.compile(rf"`({FILE}):(\d+)(?:-\d+)?(#[0-9a-f]{{8}})?`")
DEFAULTS: dict[str, list[str]] = {"drift_skip": []}


def line_problems(rel: str, text: str) -> list[str]:
    out: list[str] = []
    for no, raw in split_doc(text.splitlines()).prose:
        for m in WORD_CITE.finditer(raw):
            out.append(f"{rel}:{no}: DR-01 `{m.group(1)}` line {m.group(2)}: cite a symbol, not a line number")
        for m in COLON_CITE.finditer(raw):
            if not m.group(3):
                out.append(f"{rel}:{no}: DR-02 `{m.group(1)}:{m.group(2)}` has no #hash: cite a symbol or add the hash")
    return out


def skipped(rel: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel, p) for p in patterns)


def lint(root: Path) -> tuple[list[str], int]:
    patterns = [str(p) for p in typed_table(root, "lints", DEFAULTS)["drift_skip"]]
    files = [f for f in md_files(root) if not skipped(f.relative_to(root).as_posix(), patterns)]
    problems = [p for f in files for p in line_problems(f.relative_to(root).as_posix(), f.read_text(encoding="utf-8"))]
    return problems, len(files)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Docs cite symbols or hashed lines, not bare line numbers.")
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    try:
        problems, count = lint(resolve_root(args.root))
    except ConfigError as exc:
        print(f"lint-drift: {exc}", file=sys.stderr)
        return 2
    for line in problems:
        print(line)
    print(f"lint-drift: {len(problems)} problems in {count} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
