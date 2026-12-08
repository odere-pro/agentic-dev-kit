"""Read one input file into one `Document`."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Document(BaseModel):
    model_config = ConfigDict(frozen=True)

    doc_id: str
    text: str
    taken: date


def read_document(path: Path) -> Document:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Document(doc_id=str(data["id"]), text=str(data["text"]), taken=date.fromisoformat(data["taken"]))
