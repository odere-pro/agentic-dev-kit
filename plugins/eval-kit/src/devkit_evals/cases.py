"""Eval case and threshold files: schemas, loading and the held-out digest.

`eval/cases.yaml` holds labelled cases; `eval/thresholds.yaml` holds the bar per metric. The test split is
frozen in `eval/test.sha256`; tune on `dev` only.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError, field_validator, model_validator

CASES_FILE = "cases.yaml"
THRESHOLDS_FILE = "thresholds.yaml"
DIGEST_FILE = "test.sha256"
REQ_ID = r"^[A-Z]+-[A-Z]*\d*$"


class EvalError(Exception):
    """A case, threshold or digest file the runner cannot trust. The message names the file and the cause."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Case(_Strict):
    id: str = Field(min_length=1)
    tags: tuple[str, ...] = Field(min_length=1)
    split: Literal["dev", "test"]
    expected: dict[str, JsonValue]
    bundle: str | None = None
    input: dict[str, JsonValue] = Field(default_factory=dict)
    sample: bool = False
    second: dict[str, JsonValue] | None = None

    def digest_view(self) -> dict[str, JsonValue]:
        """The case as JSON for the digest; an absent second label set is left out so old freezes still hold."""
        return self.model_dump(mode="json", exclude={"second"} if self.second is None else None)


class CaseFile(_Strict):
    schema_: str = Field(alias="schema")
    version: int
    note: str | None = None
    required: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    mix: dict[str, int] | None = None
    split_test: int | None = None
    cases: tuple[Case, ...] = Field(min_length=1)

    @field_validator("cases")
    @classmethod
    def _unique_ids(cls, cases: tuple[Case, ...]) -> tuple[Case, ...]:
        ids = [c.id for c in cases]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate case ids: {', '.join(dupes)}")
        return tuple(sorted(cases, key=lambda c: c.id))


class Threshold(_Strict):
    req: str | tuple[str, ...]
    min: float | None = None
    max: float | None = None
    report: bool = False

    @field_validator("req")
    @classmethod
    def _req_ids(cls, req: str | tuple[str, ...]) -> str | tuple[str, ...]:
        ids = (req,) if isinstance(req, str) else req
        bad = [i for i in ids if not re.match(REQ_ID, i)]
        if not ids or bad:
            raise ValueError(f"req must be requirement ids like EK-01, not {bad or 'empty'}")
        return req

    @model_validator(mode="after")
    def _one_bound(self) -> Threshold:
        bounds = (self.min is not None) + (self.max is not None)
        if self.report and bounds:
            raise ValueError("a report-only metric has no min or max")
        if not self.report and bounds != 1:
            raise ValueError("set exactly one of min or max, or report: true")
        return self

    @property
    def req_ids(self) -> tuple[str, ...]:
        return (self.req,) if isinstance(self.req, str) else self.req


class ThresholdFile(_Strict):
    schema_: str = Field(alias="schema")
    version: int
    note: str | None = None
    metrics: dict[str, Threshold] = Field(min_length=1)


def _read_yaml(path: Path) -> object:
    if not path.is_file():
        raise EvalError(f"{path}: file not found")
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise EvalError(f"{path}: not valid YAML ({type(exc).__name__})") from exc


def _validation_message(path: Path, exc: ValidationError) -> str:
    parts = [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()]
    return f"{path}: " + "; ".join(parts)


def load_cases(eval_dir: Path) -> CaseFile:
    path = eval_dir / CASES_FILE
    try:
        return CaseFile.model_validate(_read_yaml(path))
    except ValidationError as exc:
        raise EvalError(_validation_message(path, exc)) from exc


def load_thresholds(eval_dir: Path) -> ThresholdFile:
    path = eval_dir / THRESHOLDS_FILE
    try:
        return ThresholdFile.model_validate(_read_yaml(path))
    except ValidationError as exc:
        raise EvalError(_validation_message(path, exc)) from exc


def held_out_digest(cases: Sequence[Case]) -> str:
    """SHA-256 over the test-split cases in id order, as canonical JSON."""
    held_out = sorted((c for c in cases if c.split == "test"), key=lambda c: c.id)
    blob = json.dumps([c.digest_view() for c in held_out], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def write_digest(eval_dir: Path, cases: Sequence[Case]) -> str:
    digest = held_out_digest(cases)
    (eval_dir / DIGEST_FILE).write_text(digest + "\n", encoding="utf-8")
    return digest


def check_frozen(eval_dir: Path, cases: Sequence[Case]) -> None:
    """Raise EvalError when the held-out cases differ from `eval/test.sha256`, or it is missing."""
    path = eval_dir / DIGEST_FILE
    if not path.is_file():
        raise EvalError(f"{path}: missing; the owner freezes the test split with `labels freeze` first")
    if path.read_text(encoding="utf-8").strip() != held_out_digest(cases):
        raise EvalError(f"{path}: held-out test cases changed since freeze; the runner refuses to run")
