"""Typed reads of `devkit.toml` tables for the harness tools. A wrong type names its key and exits 2."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import devkit_config


class ConfigError(Exception):
    """`devkit.toml` is unreadable, or a key has the wrong type."""


def _matches(value: object, default: object) -> bool:
    if isinstance(value, bool) or isinstance(default, bool):
        return isinstance(value, bool) and isinstance(default, bool)
    if isinstance(default, int | float):
        return isinstance(value, int | float)
    if isinstance(default, list):
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    return isinstance(value, type(default))


def typed_table(root: Path, name: str, defaults: dict[str, Any]) -> dict[str, Any]:
    """The `[name]` table merged over ``defaults``. Each key keeps the type of its default."""
    try:
        merged = devkit_config.table(root, name, defaults)
    except (ValueError, tomllib.TOMLDecodeError, OSError) as exc:
        raise ConfigError(f"devkit.toml [{name}]: {exc}") from None
    for key, default in defaults.items():
        if not _matches(merged[key], default):
            raise ConfigError(f"devkit.toml [{name}] {key} must be a {_type_name(default)}")
    return merged


def _type_name(default: object) -> str:
    if isinstance(default, bool):
        return "true or false"
    if isinstance(default, int | float):
        return "number"
    if isinstance(default, list):
        return "list of text values"
    return "text value"


EVIDENCE_DEFAULTS: dict[str, Any] = {
    "page": "out/evidence.md",
    "verdict": "out/review-verdict.json",
    "red_green": "out/red-green.jsonl",
    "intent": "{app}/docs/test-intent.md",
}
WORKLOG_DEFAULTS: dict[str, Any] = {"log": "docs/work-log.jsonl", "acceptance": "{app}/spec/acceptance.yaml"}


MUTATION_DEFAULTS: dict[str, Any] = {
    "threshold": 80,
    "target": 90,
    "report": "{app}/docs/mutation.md",
    "stage": "out/mutate",
    "stage_files": [],
}
