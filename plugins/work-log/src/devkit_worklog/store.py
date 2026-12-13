from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import MISSING, dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from devkit_config.strict import Fields
from devkit_privacy.mask import find_pii
from devkit_worklog.config import Config

PII_KINDS = ("pnr", "email", "phone")
MAX_TEXT = 300
MAX_ROW_MINUTES = 600


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _clean(text: str) -> str:
    if len(text) > MAX_TEXT:
        raise ValueError(f"keep it under {MAX_TEXT} characters; the log holds the main steps only")
    kinds = [k for k in find_pii(text) if k in PII_KINDS]
    if kinds:
        raise ValueError(f"personal data in the log ({', '.join(kinds)}); describe it without values")
    return text


ACTIVITY_KINDS = ("activity", "start", "stop")
DECISIONS = ("kept", "changed", "rejected")


def _one_of(name: str, value: object, options: tuple[str, ...]) -> None:
    if value not in options:
        raise ValueError(f"{name}: Input should be " + " or ".join(repr(o) for o in options))


def _minutes(value: object, hi: int | None) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("minutes: Input should be a valid integer")
    if value < 0:
        raise ValueError("minutes: Input should be greater than or equal to 0")
    if hi is not None and value > hi:
        raise ValueError(f"minutes: Input should be less than or equal to {hi}")


@dataclass(frozen=True)
class Activity:
    kind: str
    ts: str = field(default_factory=now)
    apps: tuple[str, ...] = ()
    files_changed: int = 0

    def __post_init__(self) -> None:
        _one_of("kind", self.kind, ACTIVITY_KINDS)


@dataclass(frozen=True)
class Row:
    app: str
    ref: str
    task: str
    tool: str
    asked: str
    got: str
    decision: str
    why: str
    kind: str = "row"
    ts: str = field(default_factory=now)
    minutes: int | None = None
    ai_wrong: str = ""
    not_delegated: str = ""

    def __post_init__(self) -> None:
        _one_of("kind", self.kind, ("row",))
        _one_of("decision", self.decision, DECISIONS)
        if self.minutes is not None:
            _minutes(self.minutes, MAX_ROW_MINUTES)
        for text in (self.task, self.tool, self.asked, self.got, self.why, self.ai_wrong, self.not_delegated):
            _clean(text)


@dataclass(frozen=True)
class Measured:
    source: str
    minutes: int
    until: str
    kind: str = "measured"
    ts: str = field(default_factory=now)

    def __post_init__(self) -> None:
        _one_of("kind", self.kind, ("measured",))
        _minutes(self.minutes, None)


@dataclass(frozen=True)
class Reflection:
    helped: str
    misled: str
    next: str
    kind: str = "reflection"
    ts: str = field(default_factory=now)

    def __post_init__(self) -> None:
        _one_of("kind", self.kind, ("reflection",))
        for text in (self.helped, self.misled, self.next):
            _clean(text)


Event = Activity | Row | Measured | Reflection
KINDS: dict[str, type[Event]] = {"row": Row, "measured": Measured, "reflection": Reflection}
ORDER: dict[type[Event], tuple[str, ...]] = {
    Activity: ("kind", "ts", "apps", "files_changed"),
    Row: (
        "kind",
        "ts",
        "app",
        "ref",
        "task",
        "tool",
        "asked",
        "got",
        "decision",
        "why",
        "minutes",
        "ai_wrong",
        "not_delegated",
    ),
    Measured: ("kind", "ts", "source", "minutes", "until"),
    Reflection: ("kind", "ts", "helped", "misled", "next"),
}
READERS: dict[str, Callable[[Fields, str], Any]] = {
    "str": Fields.text,
    "int": Fields.integer,
    "tuple[str, ...]": Fields.texts,
}


def to_json(event: Event) -> str:
    data = {name: getattr(event, name) for name in ORDER[type(event)]}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def from_mapping(model: type[Event], data: object) -> Event:
    f = Fields(data, allowed=ORDER[model])
    kwargs: dict[str, Any] = {}
    for item in fields(model):
        if item.name not in f.data and (item.default is not MISSING or item.default_factory is not MISSING):
            continue
        optional = str(item.type).endswith("| None")
        value = f.raw(item.name)
        reader = READERS[str(item.type).removesuffix(" | None")]
        kwargs[item.name] = None if optional and value is None else reader(f, item.name)
    return model(**kwargs)


def check_row(cfg: Config, row: Row) -> Row:
    if row.app not in cfg.row_apps:
        raise ValueError(f"app must be one of: {', '.join(cfg.row_apps)}")
    if not cfg.is_ref(row.ref):
        raise ValueError(f"ref must be a requirement id like AB-M4 or a block: {', '.join(cfg.words('blocks'))}")
    return row


def append(cfg: Config, event: Event) -> Path:
    path = cfg.path("activity") if isinstance(event, Activity) and event.kind == "activity" else cfg.path("log")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(to_json(event) + "\n")
    return path


def _parse(line: str) -> Event:
    data = json.loads(line)
    model = KINDS.get(str(data.get("kind")), Activity) if isinstance(data, dict) else Activity
    return from_mapping(model, data)


def read(cfg: Config) -> list[Event]:
    events: list[Event] = []
    for path in (cfg.path("log"), cfg.path("activity")):
        if path.is_file():
            events += [_parse(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return sorted(events, key=lambda e: e.ts)
