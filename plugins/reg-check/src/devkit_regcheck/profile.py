"""The regulation profile: closed fields, each with a value and `file:line` evidence.

A field with no evidence, or with the value `unknown`, counts as `unknown`. The router reads
`unknown` as "select the document". The one exception is `domain`: a domain document applies only when
the profile names its domain with evidence.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError

UNKNOWN = "unknown"
Route = Literal["local_only", "cloud_fallback", "cloud_only", "none", "unknown"]
User = Literal["clinician", "patient", "staff", "unknown"]
Domain = Literal["medical", "general", "unknown"]


class _Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence: str = Field(default="", pattern=r"^(\S+:\d+)?$")


class Flag(_Entry):
    value: StrictBool | Literal["unknown"] = "unknown"


class RouteEntry(_Entry):
    value: Route = "unknown"


class UserEntry(_Entry):
    value: User = "unknown"


class DomainEntry(_Entry):
    value: Domain = "unknown"


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    domain: DomainEntry = DomainEntry()
    personal_data: Flag = Flag()
    health_data: Flag = Flag()
    sweden: Flag = Flag()
    medical_purpose: Flag = Flag()
    uses_model: Flag = Flag()
    model_route: RouteEntry = RouteEntry()
    user_type: UserEntry = UserEntry()
    inside_ehr: Flag = Flag()
    essential_supplier: Flag = Flag()
    incident_signal: Flag = Flag()


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_name: Literal["regulation-profile"] = Field(default="regulation-profile", alias="schema")
    version: Literal[1] = 1
    app: str = ""
    fields: Fields = Fields()

    def resolved(self) -> dict[str, object]:
        out: dict[str, object] = {}
        for name in Fields.model_fields:
            entry = getattr(self.fields, name)
            out[name] = entry.value if entry.evidence else UNKNOWN
        return out


class ProfileError(ValueError):
    """The profile file is missing, is not a mapping, or breaks the closed schema."""


def _describe(err: ValidationError) -> str:
    parts = []
    for item in err.errors():
        loc = [str(p) for p in item["loc"] if p != "fields"]
        parts.append(f"field {'.'.join(loc) or '-'}: {item['msg']}")
    return "; ".join(parts)


def load_profile(path: Path) -> Profile:
    if not path.is_file():
        raise ProfileError(f"profile not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ProfileError(f"profile {path.name} must be a mapping")
    try:
        return Profile.model_validate(data)
    except ValidationError as err:
        raise ProfileError(f"profile {path.name}: {_describe(err)}") from err
