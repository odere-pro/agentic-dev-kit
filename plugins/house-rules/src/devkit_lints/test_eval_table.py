"""The eval table reads a plugin eval result and prints one row for each case and model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from devkit_lints import eval_table

pytestmark = pytest.mark.req("HR-08")


def _run(
    passed: bool, cost: float, judge: float = 0.0, seconds: float = 10.0, error: str | None = None
) -> dict[str, Any]:
    run = {"passed": passed, "score": 1.0 if passed else 0.0, "turns": 4, "costUsd": cost, "judgeCostUsd": judge}
    run["durationSeconds"] = seconds
    return {**run, "error": error} if error else run


def _result(tmp_path: Path, model: str, runs: list[dict[str, Any]]) -> Path:
    data = {
        "costUsd": sum(r["costUsd"] + r["judgeCostUsd"] for r in runs),
        "durationSeconds": 30,
        "cases": [{"name": "ste-fix-docs", "arms": {"with": runs}}, {"name": "ste-trigger", "arms": {"with": []}}],
    }
    path = tmp_path / model / "result.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_rows_sum_cost_and_count_passes(tmp_path: Path) -> None:
    path = _result(tmp_path, "haiku", [_run(True, 0.02, 0.01, 8.0), _run(False, 0.04, 0.0, 12.0)])

    rows = eval_table.rows(path)

    assert rows[0] == eval_table.Row("haiku", "ste-fix-docs", 2, 1, 0.07, 0.035, 10.0, 4.0, 0)
    assert rows[1] == eval_table.Row("haiku", "ste-trigger", 0, 0, 0.0, 0.0, 0.0, 0.0, 0)


def test_errors_are_counted(tmp_path: Path) -> None:
    path = _result(tmp_path, "haiku", [_run(False, 0.0, error="exit 1: auth")])

    assert eval_table.rows(path)[0].errors == 1


def test_markdown_table_has_a_header_and_a_total(tmp_path: Path) -> None:
    path = _result(tmp_path, "haiku", [_run(True, 0.02, 0.01)])

    text = eval_table.markdown(eval_table.rows(path))

    assert text.splitlines()[0].startswith("| Model | Case | Runs | Passed |")
    assert "| haiku | ste-fix-docs | 1 | 1 | 0.0300 | 0.0300 | 10.0 | 4.0 | 0 |" in text
    assert text.splitlines()[-1].startswith("| total | 2 cases | 1 | 1 | 0.0300 |")


def test_main_prints_the_table_and_rejects_a_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = _result(tmp_path, "haiku", [_run(True, 0.02)])

    assert eval_table.main([str(path)]) == 0
    assert "ste-fix-docs" in capsys.readouterr().out
    assert eval_table.main([str(tmp_path / "none.json")]) == 2
