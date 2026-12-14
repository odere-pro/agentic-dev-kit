from __future__ import annotations

import tomllib
from pathlib import Path

from devkit_tasks.commands import Result
from devkit_tasks.tasks import TaskError

FILE = "devkit.toml"
TABLE = "team"
KEY = "mode"
MODES = ("solo", "team", "role")
DEFAULT = "solo"


def _table(root: Path) -> dict[str, object] | None:
    path = root / FILE
    if not path.is_file():
        return None
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise TaskError(f"cannot read {FILE}: {exc}") from exc
    found = data.get(TABLE)
    if found is None:
        return None
    if not isinstance(found, dict):
        raise TaskError(f"{FILE}: [{TABLE}] must be a table")
    return found


def read_mode(root: Path) -> tuple[str, str]:
    found = _table(root) or {}
    unknown = sorted(set(found) - {KEY})
    if unknown:
        raise TaskError(f"{FILE}: [{TABLE}] has unknown keys: {', '.join(unknown)}")
    if KEY not in found:
        return DEFAULT, f"default, {FILE} sets no [{TABLE}] {KEY}"
    value = found[KEY]
    if value not in MODES:
        raise TaskError(f"{FILE}: [{TABLE}] {KEY} must be one of {', '.join(MODES)}, not {value!r}")
    return str(value), f"{FILE} [{TABLE}] {KEY}"


def command(root: Path) -> Result:
    value, source = read_mode(root)
    return Result(0, (f"mode: {value} ({source})",))
