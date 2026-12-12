from __future__ import annotations

import argparse
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

from devkit_lints import resolve_root, skip_set
from devkit_lints.settings import ConfigError, typed_table

SKIP = {".venv", ".git", "out", "tmp", "__pycache__", "node_modules"}
COMMENT_MODES = ("ban", "allow")
DIRECTIVE = re.compile(
    r"^#\s*(noqa\b|type:\s*ignore|pragma:|lint-tests: ok |pii-scan: synthetic|fmt:"
    r"|-\*-|coding[:=]|SPDX-|Copyright\b|\(c\)|©|Licensed under\b)",
    re.I,
)
COMMENT_HINT = "comment in code; use a name, a type, a test or the folder AGENTS.md"
DOCSTRING_HINT = "docstring in code; move the text to the folder AGENTS.md, an ADR or TODO.md"
DESCRIPTION = (
    "No comments and no docstrings in Python code. Tool directives, a shebang, encoding lines and licence lines "
    'stay. [lints] code_comments = "allow" turns the lint off.'
)


def py_files(root: Path) -> list[Path]:
    skip = skip_set(root, SKIP)
    return sorted(p for p in root.rglob("*.py") if not skip & set(p.relative_to(root).parts))


def comments(path: Path) -> list[tuple[int, str]]:
    found = []
    source = path.read_text(encoding="utf-8")
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type != tokenize.COMMENT:
            continue
        line = tok.start[0]
        if (line == 1 and tok.string.startswith("#!")) or DIRECTIVE.match(tok.string):
            continue
        found.append((line, tok.string))
    return found


def docstrings(path: Path) -> list[tuple[int, int]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = [
        (node.lineno, (node.end_lineno or node.lineno) - node.lineno + 1)
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    ]
    return sorted(found)


def _mode(root: Path) -> str | None:
    try:
        mode = str(typed_table(root, "lints", {"code_comments": "ban"})["code_comments"])
    except ConfigError as exc:
        print(f"lint-code: {exc}", file=sys.stderr)
        return None
    if mode not in COMMENT_MODES:
        print(
            f"lint-code: devkit.toml [lints] code_comments must be one of {', '.join(COMMENT_MODES)}", file=sys.stderr
        )
        return None
    return mode


def _scan(root: Path) -> tuple[int, int, int] | None:
    n_comments = n_docs = n_lines = 0
    for path in py_files(root):
        rel = path.relative_to(root)
        try:
            found = docstrings(path)
        except SyntaxError as exc:
            print(f"lint-code: {rel}: does not parse: {exc.msg}", file=sys.stderr)
            return None
        for line, _ in comments(path):
            print(f"{rel}:{line}: {COMMENT_HINT}")
            n_comments += 1
        for line, size in found:
            print(f"{rel}:{line}: {DOCSTRING_HINT}")
            n_docs += 1
            n_lines += size
    return n_comments, n_docs, n_lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    mode = _mode(root)
    if mode is None:
        return 2
    if mode == "allow":
        print("lint-code: comments allowed")
        return 0
    counts = _scan(root)
    if counts is None:
        return 2
    n_comments, n_docs, n_lines = counts
    print(f"lint-code: {n_comments} comments, {n_docs} docstrings ({n_lines} docstring lines)")
    return 1 if n_comments or n_docs else 0


if __name__ == "__main__":
    sys.exit(main())
