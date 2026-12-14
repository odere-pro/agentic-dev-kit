from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from devkit_lints import resolve_root, skip_set
from devkit_lints.settings import ConfigError, feature_table, has_table, typed_table
from devkit_lints.structure_imports import cycles, import_problems, python_files
from devkit_lints.structure_shape import agents_problems, todo_problems
from devkit_lints.structure_tables import (
    feature_map,
    file_table_problems,
    layout_problems,
    map_problems,
    tests_folder_problems,
)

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
    marker: str = ""
    code: tuple[str, ...] = (".py",)
    file_table: bool = False
    feature_map: bool = False
    imports: bool = False
    public: bool = False
    banned: tuple[str, ...] = ()
    only_at: dict[str, str] = field(default_factory=dict)
    tests_named: bool = False


def _safe(pattern: str) -> bool:
    return not pattern.startswith("/") and ".." not in Path(pattern).parts


def load(root: Path) -> Layout:
    table = typed_table(root, "structure", STRUCTURE_DEFAULTS)
    if table["tests"] not in TEST_MODES:
        raise ConfigError(f"devkit.toml [structure] tests must be one of {', '.join(TEST_MODES)}")
    more = feature_table(root)
    paths = [*table["roots"], *table["fixed"], *more["banned"], *more["only_at"].values()]
    bad = [p for p in paths if not _safe(p)]
    if bad:
        raise ConfigError(f"devkit.toml [structure] paths must stay in the repo: {', '.join(bad)}")
    skip = frozenset(skip_set(root, SKIP))
    return Layout(
        tuple(table["roots"]),
        tuple(table["fixed"]),
        table["tests"],
        skip,
        has_table(root, "frontmatter"),
        marker=more["marker"],
        code=tuple(more["code"]),
        file_table=more["file_table"],
        feature_map=more["feature_map"],
        imports=more["imports"],
        public=more["public"],
        banned=tuple(more["banned"]),
        only_at=dict(more["only_at"]),
        tests_named=more["tests_named"],
    )


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix() or "."


def is_feature(path: Path, skip: frozenset[str]) -> bool:
    name = path.name
    return path.is_dir() and not name.startswith(".") and not name.endswith(".egg-info") and name not in skip


def root_folders(root: Path, layout: Layout) -> list[Path]:
    found = {p for pattern in layout.roots for p in root.glob(pattern) if p.is_dir()}
    return sorted(found)


def feature_folders(root: Path, layout: Layout) -> list[Path]:
    return [
        c
        for r in root_folders(root, layout)
        for c in sorted(r.iterdir())
        if is_feature(c, layout.skip) and (not layout.marker or (c / layout.marker).is_file())
    ]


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
    name = None if path.parent == root else path.parent.name
    shape, mismatch = todo_problems(path.read_text(encoding="utf-8"), name, "todo" if front else None)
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
    return out + lone_todos(root, layout, features) + feature_checks(root, layout)


def folder_checks(root: Path, folder: Path, layout: Layout) -> list[Problem]:
    out: list[Problem] = []
    if layout.file_table:
        where = rel(root, folder / "AGENTS.md")
        out.extend(Problem(where, "FS-08", text) for text in file_table_problems(folder, layout.code))
    if layout.tests_named and layout.tests == "folder" and python_files(folder, layout.skip):
        out.extend(Problem(rel(root, folder), "FS-13", text) for text in tests_folder_problems(folder, layout.skip))
    return out


def root_checks(root: Path, top: Path, names: list[str], layout: Layout) -> list[Problem]:
    path = top / "AGENTS.md"
    where = rel(root, path)
    out: list[Problem] = []
    if layout.feature_map:
        out.extend(Problem(where, "FS-09", text) for text in map_problems(top, names))
    if not (layout.imports or layout.public):
        return out
    declared = feature_map(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if layout.imports:
        out.extend(Problem(where, "FS-11", f"a cycle in the feature map: {', '.join(c)}") for c in cycles(declared))
    else:
        declared = {name: set(names) for name in names}
    found = import_problems(top, declared, names, layout.public, layout.skip, root)
    return out + [Problem(place, code, text) for place, code, text in found]


def feature_checks(root: Path, layout: Layout) -> list[Problem]:
    features = feature_folders(root, layout)
    out = [problem for folder in features for problem in folder_checks(root, folder, layout)]
    for top in root_folders(root, layout):
        out.extend(root_checks(root, top, [f.name for f in features if f.parent == top], layout))
    found = layout_problems(root, list(layout.banned), layout.only_at, layout.skip)
    return out + [Problem(place, "FS-14", text) for place, text in found]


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
