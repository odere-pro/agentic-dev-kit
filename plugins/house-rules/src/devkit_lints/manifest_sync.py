from __future__ import annotations

import json
from pathlib import Path

FIELDS = ("version", "description")


def _load(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _entry_problems(root: Path, entry: dict[str, object]) -> list[str]:
    name = str(entry.get("name", entry.get("source")))
    manifest = root / str(entry.get("source", "")) / ".claude-plugin/plugin.json"
    if not manifest.is_file():
        return [f"{name}: plugin.json is missing at {manifest.relative_to(root)}"]
    own = _load(manifest)
    return [
        f"{name}: {field} differs between marketplace.json and plugin.json"
        for field in FIELDS
        if entry.get(field) != own.get(field)
    ]


def check_manifests(root: Path) -> list[str]:
    market = root / ".claude-plugin/marketplace.json"
    if not market.is_file():
        return []
    entries = _load(market).get("plugins", [])
    listed = [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []
    return [p for entry in listed for p in _entry_problems(root, entry)]
