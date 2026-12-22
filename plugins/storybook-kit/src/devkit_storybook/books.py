from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from devkit_storybook.files import inside, load, normal, tree
from devkit_storybook.jstext import Source, Span, elements, fields, quoted, value_end
from devkit_storybook.packages import dependencies, scripts

MAIN = re.compile(r"main\.(?:ts|tsx|js|mjs|mts|cjs)")
CONFIG_FLAG = re.compile(r"""(?:\s-c|--config-dir)[ =]+["']?([^\s"']+)""")
RUNS_STORYBOOK = re.compile(r"\b(?:storybook|sb)\b")
KEY = r"(?<![\w$.-])[\"']?{name}[\"']?\s*[:=](?![=>])\s*"
GLOB = re.compile(r"[*?{}()\[\]!@+|]")
NOT_ADDONS = frozenset({"package.json", "."})


@dataclass(frozen=True)
class Storybook:
    root: Path
    folder: Path
    config: Path | None
    main: Source | None


def _main_file(config: Path) -> Path | None:
    if not config.is_dir():
        return None
    return next((p for p in sorted(config.iterdir()) if MAIN.fullmatch(p.name)), None)


def _script_configs(folder: Path) -> list[Path]:
    commands = [c for c in scripts(folder).values() if RUNS_STORYBOOK.search(c)]
    return [normal(folder / found) for command in commands for found in CONFIG_FLAG.findall(command)]


def _configs(root: Path, files: Iterable[Path], packages: list[Path]) -> dict[Path, Path]:
    found = {p.parent: p.parent.parent for p in files if p.parent.name == ".storybook" and MAIN.fullmatch(p.name)}
    for folder in packages:
        for config in _script_configs(folder):
            if inside(root, config) and _main_file(config):
                found.setdefault(config, folder)
    return found


def find(root: Path, files: list[Path] | None = None) -> list[Storybook]:
    files = tree(root) if files is None else files
    packages = [p.parent for p in files if p.name == "package.json"]
    configs = _configs(root, files, packages)
    books = []
    for config, folder in configs.items():
        main = _main_file(config)
        books.append(Storybook(root, folder, config, load(root, main) if main else None))
    taken = list(configs.values())
    for folder in packages:
        if "storybook" in dependencies(folder) and not any(inside(folder, other) for other in taken):
            books.append(Storybook(root, folder, None, None))
    return sorted(books, key=lambda b: (b.folder.as_posix(), str(b.config)))


def _value(main: Source, name: str) -> Span | None:
    found = re.search(KEY.format(name=name), main.code)
    return (found.end(), value_end(main.mask, found.end())) if found else None


def _name(main: Source, span: Span, key: str = "name") -> str | None:
    start = span[0] + len(main.code[slice(*span)]) - len(main.code[slice(*span)].lstrip())
    if main.code[start : start + 1] == "{":
        inner = fields(main, start).get(key)
        return _name(main, inner) if inner else None
    return next((text for text in quoted(main, span) if text not in NOT_ADDONS), None)


def framework(main: Source | None) -> str | None:
    span = _value(main, "framework") if main else None
    return _name(main, span) if main and span else None


def _entries(main: Source, name: str, key: str) -> list[str]:
    span = _value(main, name)
    start = main.mask.find("[", *span) if span else -1
    if start < 0:
        return []
    out: list[str] = []
    for item in elements(main, start):
        if main.code[slice(*item)].lstrip().startswith("..."):
            out += [text for text in quoted(main, item) if "/" in text]
        else:
            found = _name(main, item, key)
            out += [found] if found else []
    return list(dict.fromkeys(out))


def addons(main: Source | None) -> list[str]:
    return _entries(main, "addons", "name") if main else []


def story_globs(main: Source | None) -> list[str]:
    return _entries(main, "stories", "directory") if main else []


def _glob_folder(pattern: str) -> str:
    parts = pattern.split("/")
    kept = []
    for part in parts[:-1]:
        if GLOB.search(part):
            break
        kept.append(part)
    whole = not GLOB.search(pattern) and "." not in parts[-1].strip(".")
    return pattern if whole else "/".join(kept) or "."


def story_roots(book: Storybook) -> list[Path]:
    if book.config is None:
        return []
    config = book.config
    found = [
        normal(config / _glob_folder(p)) for p in story_globs(book.main) if not p.startswith(("!", "/")) and p.strip()
    ]
    return sorted({p for p in found if inside(book.root, p)})
