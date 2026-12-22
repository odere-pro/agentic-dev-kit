from __future__ import annotations

import os
from pathlib import Path

from devkit_storybook.jstext import Source, source

SKIP = frozenset(
    {"node_modules", "dist", "build", "storybook-static", ".git", ".next", ".svelte-kit", ".astro", ".venv"}
)
WORKTREES = (".claude", "worktrees")
STATIC_BUILD = frozenset({"iframe.html", "index.json"})
MAX_BYTES = 1_000_000


class BadInput(ValueError):
    pass


def tree(root: Path) -> list[Path]:
    out: list[Path] = []
    for folder, names, files in os.walk(root):
        here = Path(folder)
        if set(files) >= STATIC_BUILD:
            names.clear()
            continue
        names[:] = sorted(n for n in names if n not in SKIP and (here.name, n) != WORKTREES)
        out.extend(here / name for name in files)
    return sorted(out)


def rel(root: Path, path: Path) -> str:
    return Path(os.path.relpath(path, root)).as_posix()


def inside(folder: Path, path: Path) -> bool:
    return path == folder or folder in path.parents


def normal(path: Path) -> Path:
    return Path(os.path.normpath(path))


def read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def load(root: Path, path: Path) -> Source:
    return source(rel(root, path), read(path))


def folder(value: Path) -> Path:
    if not value.is_dir():
        raise BadInput(f"{value.name} is not a folder")
    return value.resolve()


def upward(start: Path, root: Path) -> list[Path]:
    return [p for p in (start, *start.parents) if inside(root, p)]


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"
