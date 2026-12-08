"""A loader that accepts any models file."""

from pathlib import Path


def load(path: Path) -> dict[str, object]:
    return {"path": path.name}
