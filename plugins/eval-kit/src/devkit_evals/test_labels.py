from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from devkit_evals.cases import held_out_digest, load_cases
from devkit_evals.labels import main

pytestmark = pytest.mark.req("EK-01")

APP = "demo-app"


def _doc() -> dict[str, object]:
    return {
        "schema": "demo-cases",
        "version": 1,
        "required": {"all": ["ecg"], "pair": ["same_group"]},
        "mix": {"single": 2, "pair": 1},
        "split_test": 1,
        "cases": [
            {"id": "a", "tags": ["single"], "split": "dev", "expected": {"ecg": "present"}},
            {"id": "b", "tags": ["single"], "split": "test", "expected": {"ecg": "missing"}},
            {"id": "c", "tags": ["pair"], "split": "dev", "expected": {"ecg": "present", "same_group": True}},
        ],
    }


def _write(root: Path, doc: dict[str, object]) -> Path:
    eval_dir = root / APP / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "cases.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    return eval_dir


def _check(root: Path) -> int:
    return main(["check", "--app", APP, "--root", str(root)])


def test_clean_file_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, _doc())
    assert _check(tmp_path) == 0
    assert "0 problems in 3 cases" in capsys.readouterr().out


def test_missing_label_is_named_per_case(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc()
    doc["cases"][2]["expected"] = {"ecg": "present"}  # type: ignore[index]
    _write(tmp_path, doc)
    assert _check(tmp_path) == 1
    assert "case c: no label for same_group" in capsys.readouterr().err


def test_wrong_mix_is_reported_per_tag(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc()
    doc["mix"] = {"single": 3, "pair": 1, "injection": 1}
    _write(tmp_path, doc)
    assert _check(tmp_path) == 1
    err = capsys.readouterr().err
    assert "mix: tag single has 2 cases, mix says 3" in err
    assert "mix: tag injection has 0 cases, mix says 1" in err


def test_wrong_split_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc()
    doc["split_test"] = 2
    _write(tmp_path, doc)
    assert _check(tmp_path) == 1
    assert "split: 1 test cases, split_test says 2" in capsys.readouterr().err


def test_unknown_field_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc()
    doc["cases"][0]["labels"] = {}  # type: ignore[index]
    _write(tmp_path, doc)
    assert _check(tmp_path) == 1
    assert "cases.0.labels: Extra inputs are not permitted" in capsys.readouterr().err


def test_duplicate_id_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _doc()
    doc["cases"][1]["id"] = "a"  # type: ignore[index]
    _write(tmp_path, doc)
    assert _check(tmp_path) == 1
    assert "duplicate case ids: a" in capsys.readouterr().err


def test_missing_file_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _check(tmp_path) == 1
    assert "file not found" in capsys.readouterr().err


def test_freeze_writes_digest_of_test_split_only(tmp_path: Path) -> None:
    eval_dir = _write(tmp_path, _doc())
    assert main(["freeze", "--app", APP, "--root", str(tmp_path)]) == 0
    digest = (eval_dir / "test.sha256").read_text(encoding="utf-8").strip()
    assert digest == held_out_digest(load_cases(eval_dir).cases)
    doc = _doc()
    doc["cases"][0]["expected"] = {"ecg": "missing"}  # type: ignore[index]
    assert held_out_digest(load_cases(_write(tmp_path, doc)).cases) == digest
