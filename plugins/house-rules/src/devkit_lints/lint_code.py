"""No comments in Python code (`python -m devkit_lints.lint_code`).

Names, types and tests explain the code; docs live in the feature folder's AGENTS.md.
Allowed: tool directives (`noqa`, `type: ignore`, `pragma`, `lint-tests: ok`, `pii-scan: synthetic`,
`fmt:`), encoding lines, licence lines (`SPDX-`, `Copyright`, `Licensed under`) and a shebang on line 1.
Docstrings are allowed. ``ste_source`` skips the same licence and encoding lines.
`[lints] code_comments = "allow"` turns the lint off. The default is "ban".
"""

from __future__ import annotations

import argparse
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        mode = typed_table(root, "lints", {"code_comments": "ban"})["code_comments"]
    except ConfigError as exc:
        print(f"lint-code: {exc}", file=sys.stderr)
        return 2
    if mode not in COMMENT_MODES:
        print(
            f"lint-code: devkit.toml [lints] code_comments must be one of {', '.join(COMMENT_MODES)}", file=sys.stderr
        )
        return 2
    if mode == "allow":
        print("lint-code: comments allowed")
        return 0
    total = 0
    for path in py_files(root):
        for line, _ in comments(path):
            print(f"{path.relative_to(root)}:{line}: comment in code; use a name, a type, a test or AGENTS.md")
            total += 1
    print(f"lint-code: {total} comments")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
