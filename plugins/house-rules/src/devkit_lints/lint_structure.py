from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_lints import resolve_root, skip_set
from devkit_lints.settings import ConfigError, has_table, typed_table
from devkit_lints.structure_shape import agents_problems, todo_problems

SKIP = {".venv", ".git", "out", "tmp", "__pycache__", "node_modules"}
TEST_MODES = ("folder", "beside", "off")
STRUCTURE_DEFAULTS: dict[str, Any] = {"roots": ["src"], "fixed": [], "tests": "folder"}
DESCRIPTION = (
    "Each feature folder has an AGENTS.md, a TODO.md and tests. Each TODO.md has an AGENTS.md next to it. "
    "devkit.toml [structure] sets the feature roots, the fixed folders and where tests sit."
)


@dataclass(frozen=True)
class Problem:
    where: str
    code: str
    text: str

    def __str__(self) -> str:
        return f"{self.where}: {self.code} {self.text}"


@dataclass(frozen=True)
class Layout:
    roots: tuple[str, ...]
    fixed: tuple[str, ...]
    tests: str
    skip: frozenset[str]
    front: bool = False


def _safe(pattern: str) -> bool:
    return not pattern.startswith("/") and ".." not in Path(pattern).parts


def load(root: Path) -> Layout:
    table = typed_table(root, "structure", STRUCTURE_DEFAULTS)
    if table["tests"] not in TEST_MODES:
        raise ConfigError(f"devkit.toml [structure] tests must be one of {', '.join(TEST_MODES)}")
    bad = [p for p in [*table["roots"], *table["fixed"]] if not _safe(p)]
    if bad:
        raise ConfigError(f"devkit.toml [structure] paths must stay in the repo: {', '.join(bad)}")
    skip = frozenset(skip_set(root, SKIP))
    return Layout(tuple(table["roots"]), tuple(table["fixed"]), table["tests"], skip, has_table(root, "frontmatter"))


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix() or "."


def is_feature(path: Path, skip: frozenset[str]) -> bool:
    name = path.name
    return path.is_dir() and not name.startswith(".") and not name.endswith(".egg-info") and name not in skip


def root_folders(root: Path, layout: Layout) -> list[Path]:
    found = {p for pattern in layout.roots for p in root.glob(pattern) if p.is_dir()}
    return sorted(found)


def feature_folders(root: Path, layout: Layout) -> list[Path]:
    return [c for r in root_folders(root, layout) for c in sorted(r.iterdir()) if is_feature(c, layout.skip)]


def agents_check(root: Path, folder: Path, named: bool, front: bool = False) -> list[Problem]:
    path = folder / "AGENTS.md"
    where = rel(root, path)
    if not path.is_file():
        return [Problem(where, "FS-01", "missing")]
    name = folder.name if named else None
    return [
        Problem(where, "FS-02", text)
        for text in agents_problems(path.read_text(encoding="utf-8"), name, "agents" if front else None)
    ]


def todo_check(root: Path, path: Path, front: bool = False) -> list[Problem]:
    where = rel(root, path)
    if not path.is_file():
        return [Problem(where, "FS-03", "missing")]
    shape, mismatch = todo_problems(path.read_text(encoding="utf-8"), path.parent.name, "todo" if front else None)
    out = [Problem(where, "FS-04", text) for text in shape]
    if mismatch:
        out.append(Problem(where, "FS-05", mismatch))
    return out


def has_tests(folder: Path, mode: str) -> bool:
    if mode == "folder":
        return any((folder / "tests").glob("test_*.py"))
    return any(folder.rglob("test_*.py"))


def tests_check(root: Path, folder: Path, mode: str) -> list[Problem]:
    if mode == "off" or has_tests(folder, mode):
        return []
    place = rel(root, folder / "tests") if mode == "folder" else rel(root, folder)
    return [Problem(rel(root, folder), "FS-07", f"no test_*.py file in {place}")]


def visible_todos(root: Path, skip: frozenset[str]) -> Iterator[Path]:
    for path in sorted(root.rglob("TODO.md")):
        parts = path.relative_to(root).parts[:-1]
        if not any(part.startswith(".") or part in skip for part in parts):
            yield path


def lone_todos(root: Path, layout: Layout, features: set[Path]) -> list[Problem]:
    return [
        Problem(rel(root, path), "FS-06", "no AGENTS.md in the same folder")
        for path in visible_todos(root, layout.skip)
        if path not in features and not (path.parent / "AGENTS.md").is_file()
    ]


def lint(root: Path, layout: Layout) -> list[Problem]:
    out: list[Problem] = []
    for fixed in layout.fixed:
        out.extend(agents_check(root, root / fixed, named=False, front=layout.front))
    for folder in root_folders(root, layout):
        out.extend(agents_check(root, folder, named=True, front=layout.front))
    for folder in feature_folders(root, layout):
        out.extend(agents_check(root, folder, named=True, front=layout.front))
        out.extend(todo_check(root, folder / "TODO.md", layout.front))
        out.extend(tests_check(root, folder, layout.tests))
    features = {f / "TODO.md" for f in feature_folders(root, layout)}
    for path in visible_todos(root, layout.skip):
        if path not in features and (path.parent / "AGENTS.md").is_file():
            out.extend(todo_check(root, path, layout.front))
    return out + lone_todos(root, layout, features)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        layout = load(root)
    except ConfigError as exc:
        print(f"lint-structure: {exc}", file=sys.stderr)
        return 2
    problems = lint(root, layout)
    for problem in problems:
        print(problem)
    print(f"lint-structure: {len(problems)} problems in {len(feature_folders(root, layout))} feature folders")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
