from __future__ import annotations

import json
from datetime import date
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


def _two_case_result(tmp_path: Path, model: str) -> Path:
    good, bad = [_run(True, 0.02)], [_run(True, 0.01), _run(False, 0.03)]
    data = {"cases": [{"name": "a", "arms": {"with": good}}, {"name": "b", "arms": {"with": bad}}]}
    path = tmp_path / model / "result.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.req("R5-B2")
def test_summary_counts_a_case_as_passed_when_all_its_runs_pass(tmp_path: Path) -> None:
    rows = eval_table.rows(_two_case_result(tmp_path, "haiku"))

    assert eval_table.summary(rows, "2026-12-13") == "| 2026-12-13 | haiku | 2 | 1 | 50.0 % | 0.0600 |"


@pytest.mark.req("R5-B2")
def test_record_creates_the_file_with_a_title_an_intro_and_the_header(tmp_path: Path) -> None:
    target = tmp_path / "docs" / "evals.md"
    result = _two_case_result(tmp_path, "haiku")

    code = eval_table.main([str(result), "--record", str(target), "--date", "2026-12-13"])

    lines = target.read_text(encoding="utf-8").splitlines()
    assert code == 0
    assert lines[0].startswith("# ")
    assert "| Date | Model | Cases | Passed | Pass rate | Cost USD |" in lines
    assert lines[-1] == "| 2026-12-13 | haiku | 2 | 1 | 50.0 % | 0.0600 |"


@pytest.mark.req("R5-B2")
def test_record_appends_one_row_for_each_result_and_keeps_old_rows(tmp_path: Path) -> None:
    target = tmp_path / "evals.md"
    first, second = _two_case_result(tmp_path / "one", "haiku"), _two_case_result(tmp_path / "two", "sonnet")

    eval_table.main([str(first), "--record", str(target), "--date", "2026-12-12"])
    eval_table.main([str(second), "--record", str(target), "--date", "2026-12-13"])

    lines = target.read_text(encoding="utf-8").splitlines()
    assert lines[-2].startswith("| 2026-12-12 | haiku |")
    assert lines[-1].startswith("| 2026-12-13 | sonnet |")
    assert sum(line.startswith("| Date |") for line in lines) == 1


@pytest.mark.req("R5-B2")
def test_record_takes_the_date_from_the_injected_clock(tmp_path: Path) -> None:
    target = tmp_path / "evals.md"
    result = _two_case_result(tmp_path, "haiku")

    eval_table.main([str(result), "--record", str(target)], today=lambda: date(2027, 1, 2))

    assert target.read_text(encoding="utf-8").splitlines()[-1].startswith("| 2027-01-02 |")


@pytest.mark.req("R5-B2")
def test_record_rejects_a_bad_date_and_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "evals.md"
    result = _two_case_result(tmp_path, "haiku")

    code = eval_table.main([str(result), "--record", str(target), "--date", "13/12/2026"])

    assert code == 2
    assert "13/12/2026" in capsys.readouterr().err
    assert not target.exists()
