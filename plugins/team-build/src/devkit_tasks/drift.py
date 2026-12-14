from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

from devkit_tasks.fingerprint import GitRunner

HEX = re.compile(r"[0-9a-f]{7,64}")
GONE = "gone"
STATUS_START = 3
MOVED = frozenset("RC")


def _hash(root: Path, git: GitRunner, path: str) -> str:
    if not (root / path).is_file():
        return GONE
    return git(["hash-object", "--", path], root).strip() or GONE


def _dirty(root: Path, git: GitRunner) -> list[str]:
    entries = git(["status", "--porcelain=v1", "-z", "-uall"], root).split("\0")
    found, skip = [], False
    for entry in entries:
        if skip or len(entry) <= STATUS_START:
            skip = False
            continue
        skip = entry[0] in MOVED
        found.append(entry[STATUS_START:])
    return found


def _committed(root: Path, git: GitRunner, base: str, head: str) -> list[str]:
    if not HEX.fullmatch(base) or head == base:
        return []
    names = git(["diff", "--name-only", "-z", base, "HEAD"], root).split("\0")
    return [f"COMMITTED {name}" for name in names if name]


def body_lines(root: Path, git: GitRunner, files: Sequence[str], base: str) -> list[str]:
    head = git(["rev-parse", "HEAD"], root).strip() or "none"
    lines = [f"HEAD {head}"]
    lines += [f"DIRTY {_hash(root, git, path)} {path}" for path in _dirty(root, git)]
    lines += _committed(root, git, base, head)
    lines += [f"FILE {_hash(root, git, path)} {path}" for path in files]
    return lines


def saved_lines(state: Path) -> list[str]:
    if not state.is_file():
        return []
    return [f"SAVED {line}" for line in state.read_text(encoding="utf-8").splitlines()]


def write_lines(path: Path, lines: Sequence[str], append: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a" if append else "w", encoding="utf-8") as out:
        out.write("".join(f"{line}\n" for line in lines))


def take_print(
    root: Path, git: GitRunner, files: Sequence[str], state: Path | None, base: str, head_lines: Sequence[str]
) -> list[str]:
    saved = saved_lines(state) if state else []
    body = body_lines(root, git, files, base)
    if state and head_lines:
        write_lines(state, [*head_lines, *body], append=False)
    return [*saved, *body]
