"""The `[hooks]` table of devkit.toml for the house-rules hooks, and the ruff settings that they allow.

Keys: `python_fix` turns on the fix after an edit, `stop_check` turns on the check at Stop, and `fix_exclude`
lists `fnmatch` patterns of project paths that both hooks leave alone. Both hooks are off by default.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from hook_io import HookError

CONFIG = "devkit.toml"
FIX = f"Fix {CONFIG}"
RUFF_FILES = ("pyproject.toml", "ruff.toml", ".ruff.toml")
FLAGS = ("python_fix", "stop_check")
KEYS = frozenset({*FLAGS, "fix_exclude"})


@dataclass(frozen=True)
class HookSettings:
    python_fix: bool = False
    stop_check: bool = False
    fix_exclude: tuple[str, ...] = ()

    def excluded(self, relative: str) -> bool:
        return any(fnmatch(relative, pattern) for pattern in self.fix_exclude)


def _table(root: Path) -> dict[str, Any]:
    path = root / CONFIG
    if not path.is_file():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise HookError("bad-config", f"{CONFIG} cannot be read ({type(error).__name__})", FIX) from error
    table = data.get("hooks", {})
    if not isinstance(table, dict):
        raise HookError("bad-config", f"{CONFIG} [hooks] is not a table", FIX)
    return table


def load(root: Path) -> HookSettings:
    """The settings of the project. A wrong key or type is a HookError that names the key, never the value."""
    table = _table(root)
    for key in sorted(set(table) - KEYS):
        raise HookError("bad-config", f"{CONFIG} [hooks] has an unknown key {key}", FIX)
    for key in FLAGS:
        if not isinstance(table.get(key, False), bool):
            raise HookError("bad-config", f"{CONFIG} [hooks] key {key} is not true or false", FIX)
    exclude = table.get("fix_exclude", [])
    if not isinstance(exclude, list) or not all(isinstance(p, str) for p in exclude):
        raise HookError("bad-config", f"{CONFIG} [hooks] key fix_exclude is not a list of strings", FIX)
    return HookSettings(bool(table.get("python_fix")), bool(table.get("stop_check")), tuple(exclude))


def ruff_config(root: Path) -> tuple[str, ...]:
    """Ruff looks upward from each file for its settings. Stop it from reading any above the project."""
    return () if any((root / name).is_file() for name in RUFF_FILES) else ("--isolated",)
