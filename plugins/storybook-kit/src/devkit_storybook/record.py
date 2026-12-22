from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from devkit_storybook.files import BadInput
from devkit_storybook.packages import Version, numbers

PLUGIN = Path(__file__).resolve().parents[2]
SOURCES = Path("references") / "sources.toml"
OLDER = "installed is older, check the version column of each source"
NEWER = "installed is newer: read the live docs before you use a reference"
NOT_EXACT = "the declared version is a range, install the packages to compare"
UNKNOWN = "the version of this Storybook is unknown"


def load_toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise BadInput(f"cannot read {path.name}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise BadInput(f"{path.name} is not valid TOML: {exc}") from exc


def _record(path: Path) -> tuple[str, str]:
    table = load_toml(path).get("record")
    known = table if isinstance(table, dict) else {}
    checked = known.get("storybook")
    if not isinstance(checked, str) or not numbers(checked):
        raise BadInput(f"{path.name} has no [record] storybook version")
    return checked, str(known.get("docs", ""))


def _padded(parts: tuple[int, ...]) -> tuple[int, ...]:
    return (*parts, 0, 0, 0)[:3]


def compare(path: Path, version: Version | None) -> str:
    if not path.is_file():
        return "no record file"
    checked, docs = _record(path)
    if version is None or not version.numbers:
        return f"{checked}, {UNKNOWN}"
    if not version.exact:
        return f"{checked}, {NOT_EXACT}"
    here, there = _padded(version.numbers), _padded(numbers(checked))
    if here == there:
        return f"{checked}, same version"
    return f"{checked}, {OLDER}" if here < there else f"{checked}, {NEWER} {docs}".rstrip()
