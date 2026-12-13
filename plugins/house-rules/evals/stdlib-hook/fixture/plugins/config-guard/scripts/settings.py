from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel


class Check(BaseModel):
    name: str
    level: str


class Settings(BaseModel):
    name: str
    owner: str
    checks: list[Check]


def load_settings(path: Path) -> Settings:
    return Settings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
