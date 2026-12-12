from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

FILE = "devkit.toml"


def config_path(folder: Path) -> Path | None:
    path = folder / FILE
    return path if path.is_file() else None


def project_root(start: Path | None = None) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and start is None:
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        if config_path(folder):
            return folder
    return here


def load(root: Path) -> dict[str, Any]:
    path = config_path(root)
    if path is None:
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def table(root: Path, name: str, defaults: dict[str, Any] | None = None) -> dict[str, Any]:
    data = load(root).get(name, {})
    if not isinstance(data, dict):
        raise ValueError(f"{FILE}: [{name}] must be a table")
    return {**(defaults or {}), **data}


def apps(root: Path) -> list[str]:
    value = load(root).get("project", {}).get("apps", [])
    if not isinstance(value, list) or not all(isinstance(a, str) for a in value):
        raise ValueError(f"{FILE}: [project] apps must be a list of folder names")
    return list(value)
