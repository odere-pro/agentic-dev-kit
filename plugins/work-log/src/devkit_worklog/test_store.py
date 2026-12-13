from __future__ import annotations

import json

import pytest

from devkit_config.strict import SchemaError
from devkit_worklog.store import Activity, Event, Measured, Reflection, Row, from_mapping, to_json

pytestmark = pytest.mark.req("SO-04")

TS = "2026-12-13T10:00:00+00:00"
ROW = {"app": "a", "ref": "A-M1", "task": "t", "tool": "x", "asked": "q", "got": "r", "decision": "kept", "why": "w"}


def test_an_event_is_one_compact_json_line_in_field_order() -> None:
    row = Row(**ROW, ts=TS, minutes=5)
    assert to_json(row) == (
        '{"kind":"row","ts":"2026-12-13T10:00:00+00:00","app":"a","ref":"A-M1","task":"t","tool":"x",'
        '"asked":"q","got":"r","decision":"kept","why":"w","minutes":5,"ai_wrong":"","not_delegated":""}'
    )
    assert from_mapping(Row, json.loads(to_json(row))) == row


def test_each_kind_reads_back_to_the_same_event() -> None:
    events: list[Event] = [
        Activity(kind="activity", ts=TS, apps=("a",), files_changed=2),
        Measured(source="s", minutes=0, until=TS, ts=TS),
        Reflection(helped="h", misled="m", next="n", ts=TS),
        Row(**ROW, ts=TS),  # type: ignore[arg-type]
    ]
    for event in events:
        assert from_mapping(type(event), json.loads(to_json(event))) == event


def test_the_hook_line_of_the_activity_script_reads() -> None:
    line = {"kind": "activity", "ts": TS, "apps": ["a", "b"], "files_changed": 3}
    assert from_mapping(Activity, line) == Activity(kind="activity", ts=TS, apps=("a", "b"), files_changed=3)


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"decision": "maybe"}, "decision: Input should be"),
        ({"minutes": 601}, "less than or equal to 600"),
        ({"minutes": -1}, "greater than or equal to 0"),
        ({"minutes": True}, "valid integer"),
        ({"why": "x" * 301}, "keep it under 300"),
    ],
)
def test_bad_rows_are_refused(change: dict[str, object], words: str) -> None:
    with pytest.raises(ValueError, match=words):
        Row(**{**ROW, **change})  # type: ignore[arg-type]


def test_a_bad_log_line_is_refused_with_the_field() -> None:
    with pytest.raises(SchemaError, match="extra: Extra inputs are not permitted"):
        from_mapping(
            Reflection, {"kind": "reflection", "ts": TS, "helped": "h", "misled": "m", "next": "n", "extra": 1}
        )
    with pytest.raises(SchemaError, match="helped: Field required"):
        from_mapping(Reflection, {"kind": "reflection", "misled": "m", "next": "n"})
    with pytest.raises(ValueError, match="kind: Input should be"):
        Activity(kind="other")
