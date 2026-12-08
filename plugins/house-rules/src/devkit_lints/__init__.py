"""House lints: test determinism, no code comments, Simplified Technical English, skill and eval layout.

The package imports ``devkit_config`` only when a lint needs the project settings. The STE modules use the standard
library only, so they run from the plugin folder with ``PYTHONPATH=<plugin>/src``.
"""

from __future__ import annotations

from pathlib import Path


def resolve_root(value: Path | None) -> Path:
    import devkit_config

    return (value or devkit_config.project_root()).resolve()


def skip_set(root: Path, base: set[str]) -> set[str]:
    """``base`` plus the folder names in `[lints] skip` of `devkit.toml`."""
    import devkit_config

    extra = devkit_config.table(root, "lints", {"skip": []})["skip"]
    return base | {str(s) for s in extra}
