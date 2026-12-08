"""A loader that rejects the models file."""

from pathlib import Path


def load(path: Path) -> dict[str, object]:
    raise ValueError("a route has no zdr")
