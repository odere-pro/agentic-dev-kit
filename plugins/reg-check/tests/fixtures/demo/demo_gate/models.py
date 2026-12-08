"""Load models.yaml and refuse a route without zero data retention."""

from pathlib import Path

import yaml


def load(path: Path) -> dict[str, object]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    for route in data["routes"].values():
        if not route.get("provider", route).get("zdr"):
            raise ValueError("a route has no zdr")
    return dict(data)
