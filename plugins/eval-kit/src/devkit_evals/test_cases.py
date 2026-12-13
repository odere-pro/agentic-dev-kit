from __future__ import annotations

from pathlib import Path

import pytest

from devkit_config.yaml_subset import dump
from devkit_evals.cases import EvalError, held_out_digest, load_cases, load_thresholds

pytestmark = pytest.mark.req("SO-04")

CASES = {
    "schema": "cases",
    "version": 1,
    "cases": [
        {
            "id": "b",
            "tags": ["single"],
            "split": "test",
            "expected": {"n": 3, "x": "é", "f": 1.5, "l": [1, None, True]},
            "input": {"text": "hi"},
        },
        {
            "id": "a",
            "tags": ["t"],
            "split": "test",
            "expected": {"k": "v"},
            "bundle": "b1",
            "sample": True,
            "second": {"k": "w"},
        },
        {"id": "c", "tags": ["t"], "split": "dev", "expected": {}},
    ],
}
PYDANTIC_DIGEST = "ccb776c83d95363e290e9f32316d382d4447886d6ffdc8fbf8d609a22352636f"


def _write(tmp_path: Path, name: str, data: object) -> Path:
    (tmp_path / name).write_text(dump(data), encoding="utf-8")
    return tmp_path


def test_the_held_out_digest_is_the_same_as_before_the_move(tmp_path: Path) -> None:
    case_file = load_cases(_write(tmp_path, "cases.yaml", CASES))
    assert [c.id for c in case_file.cases] == ["a", "b", "c"]
    assert held_out_digest(case_file.cases) == PYDANTIC_DIGEST


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"cases": []}, "cases: List should have at least 1 item"),
        ({"cases": [{"id": "a", "tags": ["t"], "split": "other", "expected": {}}]}, "cases.0.split: Input should be"),
        ({"cases": [{"id": "", "tags": ["t"], "split": "dev", "expected": {}}]}, "cases.0.id: String should have"),
        ({"mix": {"t": "two"}}, "mix.t: Input should be a valid integer"),
        ({"required": {"t": "k"}}, "required.t: Input should be a valid list of strings"),
        ({"version": "1"}, "version: Input should be a valid integer"),
    ],
)
def test_a_bad_case_file_names_the_path(tmp_path: Path, change: dict[str, object], words: str) -> None:
    with pytest.raises(EvalError, match=words):
        load_cases(_write(tmp_path, "cases.yaml", {**CASES, **change}))


def test_mix_required_and_split_test_are_read(tmp_path: Path) -> None:
    data = {**CASES, "mix": {"t": 2}, "required": {"t": ["k"]}, "split_test": 2, "note": "n"}
    case_file = load_cases(_write(tmp_path, "cases.yaml", data))
    assert (case_file.mix, case_file.required, case_file.split_test, case_file.note) == (
        {"t": 2},
        {"t": ("k",)},
        2,
        "n",
    )


def test_bad_yaml_and_a_missing_file_are_refused(tmp_path: Path) -> None:
    (tmp_path / "cases.yaml").write_text("a: &x 1\n", encoding="utf-8")
    with pytest.raises(EvalError, match="not valid YAML"):
        load_cases(tmp_path)
    with pytest.raises(EvalError, match="file not found"):
        load_thresholds(tmp_path)


@pytest.mark.parametrize(
    ("metric", "words"),
    [
        ({"req": "bad id", "min": 1}, "req must be requirement ids"),
        ({"req": [], "min": 1}, "req must be requirement ids"),
        ({"req": "EK-01", "min": 1, "report": True}, "a report-only metric has no min or max"),
        ({"req": "EK-01"}, "set exactly one of min or max"),
    ],
)
def test_a_bad_threshold_is_refused(tmp_path: Path, metric: dict[str, object], words: str) -> None:
    with pytest.raises(EvalError, match=words):
        load_thresholds(_write(tmp_path, "thresholds.yaml", {"schema": "t", "version": 1, "metrics": {"m": metric}}))


def test_thresholds_load_with_one_or_many_ids(tmp_path: Path) -> None:
    metrics = {
        "a": {"req": "EK-01", "min": 1},
        "b": {"req": ["EK-02", "EK-03"], "max": 0.5},
        "c": {"req": "EK-04", "report": True},
    }
    loaded = load_thresholds(_write(tmp_path, "thresholds.yaml", {"schema": "t", "version": 1, "metrics": metrics}))
    assert loaded.metrics["a"].min == 1.0 and loaded.metrics["a"].req_ids == ("EK-01",)
    assert loaded.metrics["b"].req_ids == ("EK-02", "EK-03")
    assert loaded.metrics["c"].report is True
    with pytest.raises(EvalError, match="metrics: Dictionary should have at least 1 item"):
        load_thresholds(_write(tmp_path, "thresholds.yaml", {"schema": "t", "version": 1, "metrics": {}}))
