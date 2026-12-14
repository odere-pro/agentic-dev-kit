from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from devkit_lints import resolve_root
from devkit_lints.lint_structure import Problem
from devkit_lints.lint_style import md_files
from devkit_lints.settings import ConfigError, context_table

DESCRIPTION = (
    "The root AGENTS.md has a Context layers table with the rows L0 to L4, each path in its Where cells exists, "
    "and each AGENTS.md stays under its line limit. devkit.toml [context] turns the lint on and sets the limits."
)
LAYERS = ("L0", "L1", "L2", "L3", "L4")
HEADING = re.compile(r"^#{1,6}\s+Context layers\s*$")
SPAN = re.compile(r"`([^`\n]+)`")
PATHLIKE = re.compile(r"^[\w.*-]+(?:/[\w.*-]+)*$")
SEPARATOR = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def layer_table(lines: list[str]) -> list[list[str]] | None:
    start = next((i for i, line in enumerate(lines) if HEADING.match(line.strip())), None)
    if start is None:
        return None
    rows: list[list[str]] = []
    for line in lines[start + 1 :]:
        text = line.strip()
        if text.startswith("#"):
            break
        if text.startswith("|"):
            rows.append(_cells(text))
        elif rows:
            break
    return [row for row in rows[1:] if not SEPARATOR.match("|" + "|".join(row) + "|")] if rows else None


def _where_index(lines: list[str]) -> int | None:
    start = next(i for i, line in enumerate(lines) if HEADING.match(line.strip()))
    head = next((_cells(line) for line in lines[start + 1 :] if line.strip().startswith("|")), [])
    return head.index("Where") if "Where" in head else None


def _exists(root: Path, span: str) -> bool:
    return any(root.glob(span)) if "*" in span else (root / span).exists()


def where_problems(root: Path, lines: list[str], rows: list[list[str]]) -> list[Problem]:
    column = _where_index(lines)
    if column is None:
        return [Problem("AGENTS.md", "CX-01", "the layer table has no Where column")]
    spans = [s for row in rows if len(row) > column for s in SPAN.findall(row[column])]
    paths = [s for s in spans if PATHLIKE.match(s) and ("/" in s or "." in s)]
    return [
        Problem("AGENTS.md", "CX-02", f"the Where path '{s}' does not exist") for s in paths if not _exists(root, s)
    ]


def table_problems(root: Path, lines: list[str]) -> list[Problem]:
    rows = layer_table(lines)
    if rows is None:
        return [Problem("AGENTS.md", "CX-01", "no 'Context layers' heading with a layer table")]
    if tuple(row[0] for row in rows) != LAYERS:
        return [Problem("AGENTS.md", "CX-01", "the layer table rows are not L0, L1, L2, L3 and L4 in this order")]
    return where_problems(root, lines, rows)


def size_problem(rel: str, lines: int, table: dict[str, int]) -> Problem | None:
    if rel == "AGENTS.md" and lines > table["max_root_lines"]:
        return Problem(rel, "CX-03", f"{lines} lines, more than max_root_lines {table['max_root_lines']}")
    if rel != "AGENTS.md" and lines > table["max_folder_lines"]:
        return Problem(rel, "CX-04", f"{lines} lines, more than max_folder_lines {table['max_folder_lines']}")
    return None


def agents_files(root: Path) -> list[str]:
    return [p.relative_to(root).as_posix() for p in md_files(root) if p.name == "AGENTS.md"]


def read_lines(root: Path, rel: str) -> list[str]:
    try:
        return (root / rel).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"{rel} cannot be read ({type(exc).__name__})") from None


def lint_with(root: Path, table: dict[str, int]) -> list[Problem]:
    top = root / "AGENTS.md"
    if not top.is_file():
        return [Problem("AGENTS.md", "CX-01", "the root AGENTS.md is missing")]
    out = table_problems(root, read_lines(root, "AGENTS.md"))
    for rel in agents_files(root):
        found = size_problem(rel, len(read_lines(root, rel)), table)
        out.extend([found] if found else [])
    return sorted(out, key=lambda p: (p.where, p.code, p.text))


def lint(root: Path) -> list[Problem]:
    table = context_table(root)
    return [] if table is None else lint_with(root, table)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        table = context_table(root)
        problems = [] if table is None else lint_with(root, table)
    except ConfigError as exc:
        print(f"lint-context: {exc}", file=sys.stderr)
        return 2
    if table is None:
        print("lint-context: off, devkit.toml has no [context] table")
        return 0
    for problem in problems:
        print(problem)
    print(f"lint-context: {len(problems)} problems in {len(agents_files(root))} AGENTS.md files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
