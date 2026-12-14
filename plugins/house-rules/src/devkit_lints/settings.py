from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

import devkit_config


class ConfigError(Exception):
    pass


def _matches(value: object, default: object) -> bool:
    if isinstance(value, bool) or isinstance(default, bool):
        return isinstance(value, bool) and isinstance(default, bool)
    if isinstance(default, int | float):
        return isinstance(value, int | float)
    if isinstance(default, list):
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    return isinstance(value, type(default))


def typed_table(root: Path, name: str, defaults: dict[str, Any]) -> dict[str, Any]:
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
    "acceptance": "{app}/spec/acceptance.yaml",
}


MUTATION_DEFAULTS: dict[str, Any] = {
    "threshold": 80,
    "target": 90,
    "report": "{app}/docs/mutation.md",
    "stage": "out/mutate",
    "stage_files": [],
}


KINDS = [
    "agents",
    "todo",
    "readme",
    "changelog",
    "adr",
    "spec",
    "design",
    "plan",
    "runbook",
    "eval",
    "record",
    "generated",
]
EXEMPT = ["**/SKILL.md", "**/agents/*.md", "**/commands/*.md", ".github/pull_request_template.md"]
FRONTMATTER_DEFAULTS: dict[str, Any] = {
    "kinds": KINDS,
    "scopes": [],
    "exempt": EXEMPT,
    "max_description": 200,
    "max_tags": 5,
}
TAG_FORM = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def has_table(root: Path, name: str) -> bool:
    try:
        return name in devkit_config.load(root)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        raise ConfigError(f"devkit.toml: {exc}") from None


def checked_frontmatter(table: dict[str, Any]) -> dict[str, Any]:
    if not table["kinds"]:
        raise ConfigError("devkit.toml [frontmatter] kinds must not be empty")
    for key in ("kinds", "scopes"):
        bad = [tag for tag in table[key] if not TAG_FORM.match(tag)]
        if bad:
            raise ConfigError(
                f"devkit.toml [frontmatter] {key} holds a tag that is not lower-case kebab case: {bad[0]}"
            )
    if "record" not in table["kinds"]:
        raise ConfigError("devkit.toml [frontmatter] kinds must hold the kind record")
    for key in ("max_description", "max_tags"):
        if not isinstance(table[key], int) or table[key] < 1:
            raise ConfigError(f"devkit.toml [frontmatter] {key} must be a whole number of 1 or more")
    return table


def frontmatter_table(root: Path, required: bool = True) -> dict[str, Any] | None:
    if required and not has_table(root, "frontmatter"):
        return None
    return checked_frontmatter(typed_table(root, "frontmatter", FRONTMATTER_DEFAULTS))


CONTEXT_DEFAULTS: dict[str, Any] = {"max_root_lines": 120, "max_folder_lines": 80, "max_pack_lines": 600}


def context_table(root: Path, required: bool = True) -> dict[str, Any] | None:
    if required and not has_table(root, "context"):
        return None
    table = typed_table(root, "context", CONTEXT_DEFAULTS)
    for key in CONTEXT_DEFAULTS:
        if not isinstance(table[key], int) or isinstance(table[key], bool) or table[key] < 1:
            raise ConfigError(f"devkit.toml [context] {key} must be a whole number of 1 or more")
    return table


FEATURE_DEFAULTS: dict[str, Any] = {
    "tests_named": False,
    "marker": "",
    "code": [".py"],
    "file_table": False,
    "feature_map": False,
    "imports": False,
    "public": False,
    "banned": [],
    "only_at": {},
}


def feature_table(root: Path) -> dict[str, Any]:
    table = typed_table(root, "structure", FEATURE_DEFAULTS)
    bad_code = [suffix for suffix in table["code"] if not re.fullmatch(r"\.[A-Za-z0-9]+", suffix)]
    if bad_code:
        raise ConfigError(f"devkit.toml [structure] code holds a value that is not a file suffix: {bad_code[0]}")
    if "/" in table["marker"]:
        raise ConfigError("devkit.toml [structure] marker must be a file name, not a path")
    only_at = table["only_at"]
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in only_at.items()):
        raise ConfigError("devkit.toml [structure] only_at must map a folder name to a path")
    return table
