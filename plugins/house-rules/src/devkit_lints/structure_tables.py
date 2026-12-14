from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path

from devkit_lints.structure_shape import SEPARATOR

FILE_HEAD = ("File", "What it holds")
MAP_HEAD = ("Feature", "What it does", "Imports")
NOT_TABLED = ("__init__.py", "conftest.py")
TEST_NAMES = ("conftest.py", "__init__.py")
TICKED = re.compile(r"`([^`]+)`")


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table(lines: list[str], head: tuple[str, ...]) -> list[list[str]] | None:
    stripped = [line.strip() for line in lines]
    for index, line in enumerate(stripped):
        if line.startswith("|") and tuple(cells(line)[: len(head)]) == head:
            rows = []
            for row in stripped[index + 1 :]:
                if not row.startswith("|"):
                    break
                if not SEPARATOR.match(row):
                    rows.append(cells(row))
            return rows
    return None


def section(text: str, heading: str) -> list[str]:
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == heading
            continue
        if inside:
            out.append(line)
    return out


def names(cell: str) -> list[str]:
    ticked = TICKED.findall(cell)
    found = ticked if ticked else [part.strip() for part in cell.split(",")]
    return [name.strip().rstrip("/") for name in found if name.strip()]


def is_code(path: Path, code: tuple[str, ...]) -> bool:
    name = path.name
    if name in NOT_TABLED or name.startswith("test_") or name.endswith("_test.py"):
        return False
    return path.is_file() and path.suffix in code


def code_files(folder: Path, code: tuple[str, ...]) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if is_code(p, code)) if folder.is_dir() else []


def matches(folder: Path, name: str) -> set[str]:
    if "*" in name:
        return {p.name for p in folder.glob(name)}
    return {name} if (folder / name).exists() else set()


def named_files(folder: Path, rows: list[list[str]]) -> tuple[set[str], list[str]]:
    covered: set[str] = set()
    missing: list[str] = []
    for row in rows:
        for name in names(row[0]):
            hits = matches(folder, name)
            covered |= hits
            if not hits:
                missing.append(name)
    return covered, missing


def file_table_problems(folder: Path, code: tuple[str, ...] = (".py",)) -> list[str]:
    path = folder / "AGENTS.md"
    files = code_files(folder, code)
    if not path.is_file():
        return []
    rows = table(section(path.read_text(encoding="utf-8"), "## How"), FILE_HEAD)
    if rows is None:
        return [f"no table | {' | '.join(FILE_HEAD)} | in ## How"] if files else []
    covered, missing = named_files(folder, rows)
    out = [f"{name} has no row in the file table" for name in files if name not in covered]
    return out + [f"the file table names {name}, which does not exist" for name in missing]


def map_rows(text: str) -> list[tuple[str, set[str]]]:
    out: list[tuple[str, set[str]]] = []
    for row in table(text.splitlines(), MAP_HEAD) or []:
        feature = names(row[0])
        if feature:
            imports = names(row[2]) if len(row) > 2 else []
            out.append((feature[0], {name for name in imports if name.lower() != "none"}))
    return out


def feature_map(text: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for feature, imports in map_rows(text):
        out[feature] = out.get(feature, set()) | imports
    return out


def map_problems(root_folder: Path, features: list[str] | None = None) -> list[str]:
    path = root_folder / "AGENTS.md"
    if features is None:
        features = sorted(p.name for p in root_folder.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    if table(text.splitlines(), MAP_HEAD) is None:
        return [f"no table | {' | '.join(MAP_HEAD)} |"] if features else []
    rows = feature_map(text)
    seen = [feature for feature, _ in map_rows(text)]
    out = [f"the feature map has {seen.count(name)} rows for {name}" for name in rows if seen.count(name) > 1]
    out += [f"the feature {name} has no row in the feature map" for name in features if name not in rows]
    return out + [
        f"the feature map names {name}, which is not a feature folder" for name in rows if name not in features
    ]


def tests_folder_problems(folder: Path, skip: frozenset[str] = frozenset()) -> list[str]:
    tests = folder / "tests"
    if not tests.is_dir():
        return []
    return [
        f"{p.relative_to(folder).as_posix()} is in a tests folder but is not a test file"
        for p in sorted(tests.rglob("*.py"))
        if not set(p.relative_to(tests).parts) & {"__pycache__", *skip}
        and not p.name.startswith("test_")
        and p.name not in TEST_NAMES
    ]


def folders(root: Path, skip: frozenset[str]) -> list[str]:
    out: list[str] = []
    for current, dirs, _ in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in skip)
        out.extend(Path(current, d).relative_to(root).as_posix() for d in dirs)
    return out


def layout_problems(
    root: Path, banned: list[str], only_at: dict[str, str], skip: frozenset[str]
) -> list[tuple[str, str]]:
    out = [
        (p.relative_to(root).as_posix(), "a banned path")
        for pattern in banned
        for p in sorted(root.glob(pattern))
        if not set(p.relative_to(root).parts[:-1]) & skip
    ]
    if not only_at:
        return out
    for rel in folders(root, skip):
        allowed = only_at.get(Path(rel).name)
        if allowed is not None and not fnmatch.fnmatchcase(rel, allowed):
            out.append((rel, f"a folder {Path(rel).name} that may sit only at {allowed}"))
    return out
