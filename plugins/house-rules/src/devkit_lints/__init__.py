from __future__ import annotations

from pathlib import Path


def resolve_root(value: Path | None) -> Path:
    import devkit_config

    return (value or devkit_config.project_root()).resolve()


def skip_set(root: Path, base: set[str]) -> set[str]:
    import devkit_config

    extra = devkit_config.table(root, "lints", {"skip": []})["skip"]
    return base | {str(s) for s in extra}
