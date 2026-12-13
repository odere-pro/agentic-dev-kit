from __future__ import annotations

import hashlib
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

GitRunner = Callable[[Sequence[str], Path], str]
MAX_LISTED = 20
SHORT = 7
NO_HEAD = "none"
COPY_CODES = ("R", "C")


@dataclass(frozen=True)
class Fingerprint:
    head: str
    files: Mapping[str, str]
    tasks: str

    def to_data(self) -> dict[str, object]:
        return {"head": self.head, "files": dict(self.files), "tasks": self.tasks}

    @staticmethod
    def from_data(data: object) -> Fingerprint:
        if not isinstance(data, dict):
            raise ValueError("fingerprint is not an object")
        head, files, tasks = data.get("head"), data.get("files"), data.get("tasks")
        listed = isinstance(files, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in files.items())
        if not (isinstance(head, str) and isinstance(tasks, str) and listed):
            raise ValueError("fingerprint has a bad head, files or tasks field")
        return Fingerprint(head, dict(files), tasks)  # type: ignore[arg-type]


@dataclass(frozen=True)
class Change:
    saved: bool
    head: tuple[str, str] | None
    files: tuple[str, ...]
    tasks: bool


def porcelain_paths(text: str) -> tuple[tuple[str, str], ...]:
    parts = text.split("\0")
    found: list[tuple[str, str]] = []
    skip = False
    for part in parts:
        if skip:
            skip = False
            continue
        if len(part) < 4:
            continue
        code = part[:2].strip()
        found.append((code, part[3:]))
        skip = any(c in code for c in COPY_CODES)
    return tuple(found)


def _digest(path: Path) -> str:
    if path.is_dir():
        return "dir"
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return "gone"


def repo_top(root: Path, git: GitRunner) -> Path:
    top = git(["rev-parse", "--show-toplevel"], root).strip()
    return Path(top) if top else root


def relative(top: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def take(root: Path, tasks: Path, git: GitRunner, ignore: Collection[Path]) -> Fingerprint:
    top = repo_top(root, git)
    skipped = frozenset(relative(top, path) for path in ignore)
    head = git(["rev-parse", "HEAD"], root).strip() or NO_HEAD
    status = git(["status", "--porcelain", "-z", "-uall"], root)
    files = {path: f"{code}:{_digest(top / path)}" for code, path in porcelain_paths(status) if path not in skipped}
    return Fingerprint(head=head, files=files, tasks=_digest(tasks))


def compare(saved: Fingerprint | None, now: Fingerprint) -> Change:
    if saved is None:
        return Change(saved=False, head=None, files=(), tasks=False)
    names = set(saved.files) | set(now.files)
    return Change(
        saved=True,
        head=(saved.head, now.head) if saved.head != now.head else None,
        files=tuple(sorted(n for n in names if saved.files.get(n) != now.files.get(n))),
        tasks=saved.tasks != now.tasks,
    )


def report(change: Change) -> tuple[str, ...]:
    if not change.saved:
        return ("changed: yes", "state: no saved print")
    if change.head is None and not change.files and not change.tasks:
        return ("changed: no",)
    lines = ["changed: yes"]
    if change.head is not None:
        lines.append(f"head: {change.head[0][:SHORT]} -> {change.head[1][:SHORT]}")
    if change.files:
        listed = ", ".join(change.files[:MAX_LISTED])
        more = len(change.files) - MAX_LISTED
        lines.append(f"files: {listed}" + (f", and {more} more" if more > 0 else ""))
    if change.tasks:
        lines.append("task file: changed")
    return tuple(lines)
