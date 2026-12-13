from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from devkit_config.strict import Fields, SchemaError, require_map
from devkit_config.strict import Path as Where
from devkit_config.yaml_subset import YamlError
from devkit_config.yaml_subset import load as load_yaml

CASES_FILE = "cases.yaml"
THRESHOLDS_FILE = "thresholds.yaml"
DIGEST_FILE = "test.sha256"
REQ_ID = r"^[A-Z]+-[A-Z]*\d*$"


class EvalError(Exception):
    pass


CASE_KEYS = ("id", "tags", "split", "expected", "bundle", "input", "sample", "second")
CASE_FILE_KEYS = ("schema", "version", "note", "required", "mix", "split_test", "cases")
THRESHOLD_KEYS = ("req", "min", "max", "report")
THRESHOLD_FILE_KEYS = ("schema", "version", "note", "metrics")


@dataclass(frozen=True)
class Case:
    id: str
    tags: tuple[str, ...]
    split: str
    expected: dict[str, Any]
    bundle: str | None = None
    input: dict[str, Any] = field(default_factory=dict)
    sample: bool = False
    second: dict[str, Any] | None = None

    def digest_view(self) -> dict[str, Any]:
        view: dict[str, Any] = {
            "id": self.id,
            "tags": list(self.tags),
            "split": self.split,
            "expected": self.expected,
            "bundle": self.bundle,
            "input": self.input,
            "sample": self.sample,
        }
        return view if self.second is None else {**view, "second": self.second}


def _case(data: object, path: Where) -> Case:
    f = Fields(data, path, allowed=CASE_KEYS)
    second = f.mapping("second", None)
    return Case(
        id=f.text("id", min_len=1),
        tags=f.texts("tags", min_len=1),
        split=f.choice("split", ("dev", "test")),
        expected=f.mapping("expected"),
        bundle=f.text("bundle", None),
        input=f.mapping("input", {}),
        sample=f.flag("sample", False),
        second=None if second is None else require_map(second, f.at("second")),
    )


@dataclass(frozen=True)
class CaseFile:
    schema: str
    version: int
    cases: tuple[Case, ...]
    note: str | None = None
    required: dict[str, tuple[str, ...]] = field(default_factory=dict)
    mix: dict[str, int] | None = None
    split_test: int | None = None


def _cases(f: Fields) -> tuple[Case, ...]:
    raw = f.raw("cases")
    if not isinstance(raw, list) or not raw:
        raise SchemaError(f.at("cases"), "List should have at least 1 item")
    cases = [_case(item, ("cases", i)) for i, item in enumerate(raw)]
    ids = [c.id for c in cases]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise SchemaError(f.at("cases"), f"duplicate case ids: {', '.join(dupes)}")
    return tuple(sorted(cases, key=lambda c: c.id))


def _int_map(f: Fields, key: str) -> dict[str, int] | None:
    raw = f.mapping(key, None)
    if raw is None:
        return None
    inner = Fields(raw, f.at(key))
    return {name: inner.integer(name) for name in inner.data}


def _case_file(data: object) -> CaseFile:
    f = Fields(data, allowed=CASE_FILE_KEYS)
    required = Fields(f.mapping("required", {}), f.at("required"))
    return CaseFile(
        schema=f.text("schema"),
        version=f.integer("version"),
        cases=_cases(f),
        note=f.text("note", None),
        required={name: required.texts(name) for name in required.data},
        mix=_int_map(f, "mix"),
        split_test=f.integer("split_test", None),
    )


@dataclass(frozen=True)
class Threshold:
    req: str | tuple[str, ...]
    min: float | None = None
    max: float | None = None
    report: bool = False

    @property
    def req_ids(self) -> tuple[str, ...]:
        return (self.req,) if isinstance(self.req, str) else self.req


def _req(f: Fields) -> str | tuple[str, ...]:
    raw = f.raw("req")
    req = raw if isinstance(raw, str) else f.texts("req")
    ids = (req,) if isinstance(req, str) else req
    bad = [i for i in ids if not re.match(REQ_ID, i)]
    if not ids or bad:
        raise SchemaError(f.at("req"), f"req must be requirement ids like EK-01, not {bad or 'empty'}")
    return req


def _threshold(data: object, path: Where) -> Threshold:
    f = Fields(data, path, allowed=THRESHOLD_KEYS)
    item = Threshold(_req(f), f.number("min", None), f.number("max", None), f.flag("report", False))
    bounds = (item.min is not None) + (item.max is not None)
    if item.report and bounds:
        raise SchemaError(path, "a report-only metric has no min or max")
    if not item.report and bounds != 1:
        raise SchemaError(path, "set exactly one of min or max, or report: true")
    return item


@dataclass(frozen=True)
class ThresholdFile:
    schema: str
    version: int
    metrics: dict[str, Threshold]
    note: str | None = None


def _threshold_file(data: object) -> ThresholdFile:
    f = Fields(data, allowed=THRESHOLD_FILE_KEYS)
    metrics = f.mapping("metrics")
    if not metrics:
        raise SchemaError(f.at("metrics"), "Dictionary should have at least 1 item")
    built = {name: _threshold(value, ("metrics", name)) for name, value in metrics.items()}
    return ThresholdFile(f.text("schema"), f.integer("version"), built, f.text("note", None))


def _read_yaml(path: Path) -> object:
    if not path.is_file():
        raise EvalError(f"{path}: file not found")
    try:
        return load_yaml(path.read_text(encoding="utf-8"), source=path.name)
    except YamlError as exc:
        raise EvalError(f"{path}: not valid YAML ({exc})") from exc


def load_cases(eval_dir: Path) -> CaseFile:
    path = eval_dir / CASES_FILE
    try:
        return _case_file(_read_yaml(path))
    except SchemaError as exc:
        raise EvalError(f"{path}: {exc}") from exc


def load_thresholds(eval_dir: Path) -> ThresholdFile:
    path = eval_dir / THRESHOLDS_FILE
    try:
        return _threshold_file(_read_yaml(path))
    except SchemaError as exc:
        raise EvalError(f"{path}: {exc}") from exc


def held_out_digest(cases: Sequence[Case]) -> str:
    held_out = sorted((c for c in cases if c.split == "test"), key=lambda c: c.id)
    blob = json.dumps([c.digest_view() for c in held_out], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def write_digest(eval_dir: Path, cases: Sequence[Case]) -> str:
    digest = held_out_digest(cases)
    (eval_dir / DIGEST_FILE).write_text(digest + "\n", encoding="utf-8")
    return digest


def check_frozen(eval_dir: Path, cases: Sequence[Case]) -> None:
    path = eval_dir / DIGEST_FILE
    if not path.is_file():
        raise EvalError(f"{path}: missing; the owner freezes the test split with `labels freeze` first")
    if path.read_text(encoding="utf-8").strip() != held_out_digest(cases):
        raise EvalError(f"{path}: held-out test cases changed since freeze; the runner refuses to run")
