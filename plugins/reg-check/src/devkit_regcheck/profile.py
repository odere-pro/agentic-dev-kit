from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from devkit_config.strict import Fields, SchemaError
from devkit_config.yaml_subset import YamlError
from devkit_config.yaml_subset import load as load_yaml

UNKNOWN = "unknown"
EVIDENCE = r"^(\S+:\d+)?$"
FLAG = (True, False, UNKNOWN)
CHOICES: dict[str, tuple[object, ...]] = {
    "domain": ("medical", "general", UNKNOWN),
    "model_route": ("local_only", "cloud_fallback", "cloud_only", "none", UNKNOWN),
    "user_type": ("clinician", "patient", "staff", UNKNOWN),
}
FIELD_NAMES = (
    "domain",
    "personal_data",
    "health_data",
    "sweden",
    "medical_purpose",
    "uses_model",
    "model_route",
    "user_type",
    "inside_ehr",
    "essential_supplier",
    "incident_signal",
)
PROFILE_KEYS = ("schema", "version", "app", "fields")


@dataclass(frozen=True)
class Entry:
    value: object = UNKNOWN
    evidence: str = ""


def _entry(name: str, data: object) -> Entry:
    f = Fields(data, ("fields", name), allowed=("value", "evidence"))
    value = f.choice("value", CHOICES.get(name, FLAG), UNKNOWN)
    return Entry(value, f.text("evidence", "", pattern=EVIDENCE))


@dataclass(frozen=True)
class Profile:
    app: str = ""
    fields: MappingProxyType[str, Entry] = field(default_factory=lambda: MappingProxyType({}))

    @classmethod
    def from_mapping(cls, data: object) -> Profile:
        f = Fields(data, allowed=PROFILE_KEYS)
        f.choice("schema", ("regulation-profile",), "regulation-profile")
        f.choice("version", (1,), 1)
        given = Fields(f.mapping("fields", {}), ("fields",), allowed=FIELD_NAMES)
        entries = {name: _entry(name, given.data[name]) for name in FIELD_NAMES if name in given.data}
        return cls(f.text("app", ""), MappingProxyType(entries))

    def resolved(self) -> dict[str, object]:
        out: dict[str, object] = {}
        for name in FIELD_NAMES:
            entry = self.fields.get(name, Entry())
            out[name] = entry.value if entry.evidence else UNKNOWN
        return out


class ProfileError(ValueError):
    pass


def _describe(err: SchemaError) -> str:
    loc = [str(p) for p in err.path if p != "fields"]
    return f"field {'.'.join(loc) or '-'}: {err.msg}"


def load_profile(path: Path) -> Profile:
    if not path.is_file():
        raise ProfileError(f"profile not found: {path}")
    try:
        data: Any = load_yaml(path.read_text(encoding="utf-8"), source=path.name)
    except YamlError as err:
        raise ProfileError(f"profile {err}") from err
    if not isinstance(data, dict):
        raise ProfileError(f"profile {path.name} must be a mapping")
    try:
        return Profile.from_mapping(data)
    except SchemaError as err:
        raise ProfileError(f"profile {path.name}: {_describe(err)}") from err
