from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

TIMEOUT = 30


class GitLog(Protocol):
    def show(self, ref: str, rel: str) -> str | None: ...

    def first_time(self, rel: str) -> datetime | None: ...

    def has_ref(self, ref: str) -> bool: ...


class TimeLog(Protocol):
    def last_time(self, rel: str) -> datetime | None: ...


@dataclass(frozen=True)
class Git:
    root: Path

    def _run(self, *args: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", "-C", str(self.root), *args], capture_output=True, text=True, timeout=TIMEOUT, check=False
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout if done.returncode == 0 else None

    def show(self, ref: str, rel: str) -> str | None:
        return self._run("show", f"{ref}:./{rel}")

    def first_time(self, rel: str) -> datetime | None:
        out = self._run("log", "--follow", "--format=%ct", "--", rel)
        stamps = out.split() if out else []
        return datetime.fromtimestamp(int(stamps[-1]), UTC) if stamps else None

    def has_ref(self, ref: str) -> bool:
        return self._run("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") is not None

    def last_time(self, rel: str) -> datetime | None:
        out = self._run("log", "-1", "--format=%ct", "--", rel)
        stamps = out.split() if out else []
        return datetime.fromtimestamp(int(stamps[0]), UTC) if stamps else None
