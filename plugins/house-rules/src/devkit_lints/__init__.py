"""House lints: test determinism, no code comments, Simplified Technical English, skill and eval layout."""

from __future__ import annotations

from pathlib import Path

import devkit_config


def resolve_root(value: Path | None) -> Path:
    return (value or devkit_config.project_root()).resolve()


def skip_set(root: Path, base: set[str]) -> set[str]:
    """``base`` plus the folder names in `[lints] skip` of `devkit.toml`."""
    extra = devkit_config.table(root, "lints", {"skip": []})["skip"]
    return base | {str(s) for s in extra}
