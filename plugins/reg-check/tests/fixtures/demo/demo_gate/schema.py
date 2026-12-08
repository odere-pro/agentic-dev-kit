"""Closed output schema: each finding names its evidence and its source."""

from pydantic import BaseModel, ConfigDict


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    evidence: str
    source: str
