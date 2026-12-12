"""Small code (`python -m devkit_lints.lint_size`): module lines and function complexity under the limits.

SZ-01 a module has more lines than `[lints] max_module_lines` (default 300).
SZ-02 a function has more complexity than `[lints] max_complexity` (default 10).
SZ-03 a module does not parse.

Complexity follows ruff `C901`: 1, plus 1 for each `if`, `elif`, loop, `except`, `try` `else` and `case` that is
not `case _`. A nested function counts alone. Test modules count only when `[lints] size_tests = true`.
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path
from typing import Any

from devkit_lints import resolve_root
from devkit_lints.lint_code import py_files
from devkit_lints.settings import ConfigError, typed_table

DEFAULTS: dict[str, Any] = {"max_module_lines": 300, "max_complexity": 10, "size_tests": False}
BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _is_test(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py") or path.name == "conftest.py"


def _own_nodes(func: ast.AST) -> list[ast.AST]:
    """The nodes of ``func``, without those inside a nested function or class."""
    found: list[ast.AST] = []
    todo = list(ast.iter_child_nodes(func))
    while todo:
        node = todo.pop()
        found.append(node)
        if not isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            todo.extend(ast.iter_child_nodes(node))
    return found


def _score(func: ast.AST) -> int:
    total = 1
    for node in _own_nodes(func):
        total += int(_adds_a_path(node))
    return total


def _adds_a_path(node: ast.AST) -> bool:
    if isinstance(node, ast.Try):
        return bool(node.orelse)
    if isinstance(node, ast.match_case):
        return not _wildcard(node)
    return isinstance(node, BRANCHES)


def _wildcard(case: ast.match_case) -> bool:
    return isinstance(case.pattern, ast.MatchAs) and case.pattern.pattern is None and case.guard is None


def _walk(node: ast.AST, prefix: str, out: dict[str, tuple[int, int]]) -> None:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, FUNCTIONS):
            name = f"{prefix}{child.name}"
            out[name] = (child.lineno, _score(child))
            _walk(child, f"{name}.", out)
        elif isinstance(child, ast.ClassDef):
            _walk(child, f"{prefix}{child.name}.", out)
        else:
            _walk(child, prefix, out)


def _scores(source: str) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    _walk(ast.parse(source), "", out)
    return out


def complexity(source: str) -> dict[str, int]:
    """The complexity of each function in ``source``, by its dotted name."""
    return {name: score for name, (_, score) in _scores(source).items()}


def check(path: Path, rel: str, cfg: dict[str, Any]) -> list[str]:
    source = path.read_text(encoding="utf-8")
    try:
        scores = _scores(source)
    except SyntaxError:
        return [f"{rel}: SZ-03 module does not parse"]
    limit = cfg["max_complexity"]
    out = [
        f"{rel}:{line}: SZ-02 function {name} has complexity {score} (max {limit})"
        for name, (line, score) in scores.items()
        if score > limit
    ]
    lines = len(source.splitlines())
    if lines > cfg["max_module_lines"]:
        out.append(f"{rel}: SZ-01 module has {lines} lines (max {cfg['max_module_lines']})")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        cfg = typed_table(root, "lints", DEFAULTS)
    except ConfigError as exc:
        print(f"lint-size: {exc}", file=sys.stderr)
        return 2
    files = [p for p in py_files(root) if cfg["size_tests"] or not _is_test(p)]
    problems = [line for p in files for line in check(p, p.relative_to(root).as_posix(), cfg)]
    for line in problems:
        print(line)
    print(f"lint-size: {len(problems)} problems in {len(files)} modules")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
