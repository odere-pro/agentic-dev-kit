"""Changed files against a base: the tracked diff plus untracked files that git does not ignore."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


class BaseError(Exception):
    """The base ref cannot be used: unknown, or it shares no history with HEAD."""


@dataclass(frozen=True)
class ChangedFile:
    path: str
    added: int
    untracked: bool


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise BaseError(f"git {args[0]} failed (exit {done.returncode})")
    return done.stdout


def merge_base(root: Path, base: str) -> str:
    if base.startswith("-"):
        raise BaseError(f"base {base!r} is not a ref")
    try:
        return git(root, "merge-base", base, "HEAD").strip()
    except BaseError:
        raise BaseError(f"no merge base between {base} and HEAD; pass BASE=<ref> that shares history") from None


def _count_lines(path: Path) -> int:
    return len(path.read_bytes().splitlines())


def changed_files(root: Path, base: str) -> list[ChangedFile]:
    """Files changed in the working tree since the merge base of `base` and HEAD, sorted by path."""
    point = merge_base(root, base)
    found: dict[str, ChangedFile] = {}
    entries = [e for e in git(root, "diff", "--numstat", "--no-renames", "-z", point).split("\0") if e]
    for entry in entries:
        added, _deleted, path = entry.split("\t", 2)
        found[path] = ChangedFile(path, int(added) if added.isdigit() else 0, untracked=False)
    for path in filter(None, git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")):
        if (root / path).is_file():
            found[path] = ChangedFile(path, _count_lines(root / path), untracked=True)
    return [found[p] for p in sorted(found)]
