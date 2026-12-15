from __future__ import annotations

import asyncio
import re
from pathlib import Path

import pytest

from devkit_evals.cases import Case, Threshold, load_cases
from devkit_evals.notes import file_digests
from devkit_evals.runner import CaseScore, Count, run_task, split_results
from devkit_evals.test_runner import _results, _run, _write_app, always_right

pytestmark = pytest.mark.req("EK-01")

APP_LINE = "Thing seen: 3 of 4 (ids only)."
MAX_WORDS = 25


def app_notes(report: object, cases: object) -> list[str]:
    return [APP_LINE]


def _notes_section(text: str) -> list[str]:
    body = text.split("## Run notes\n\n")[1].split("\n\n## ")[0]
    return [line.removeprefix("- ") for line in body.splitlines()]


def _sentences(line: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", line) if s]


def test_report_renders_generic_notes_and_the_app_given_lines(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    notes = "devkit_evals.test_notes:app_notes"
    assert _run(tmp_path, "--runs", "2", "--notes", notes, "--warm-up") in {0, 1}
    lines = _notes_section(_results(eval_dir))
    text = "\n".join(lines)
    assert APP_LINE in lines
    assert "Run size: 3 cases x 2 runs = 6 model calls." in text
    assert "Warm-up call: one model call ran before the run and took" in text
    assert "Shasum S0 (before the run) and S1 (after the run) are equal." in text
    assert "Failed thresholds:" in text
    assert all(len(s.split()) <= MAX_WORDS for line in lines for s in _sentences(line))


def test_report_has_no_app_text_when_the_app_gives_no_notes(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    _run(tmp_path, "--runs", "1")
    lines = _notes_section(_results(eval_dir))
    assert lines[0] == "Run size: 3 cases x 1 runs = 3 model calls."
    assert "Warm-up call: none ran before the run." in lines
    assert APP_LINE not in lines


def test_notes_say_when_a_watched_file_changed_during_the_run(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    before = file_digests(eval_dir)
    (eval_dir / "thresholds.yaml").write_text("changed\n", encoding="utf-8")
    after = file_digests(eval_dir)
    assert before["cases.yaml"] == after["cases.yaml"]
    assert before["thresholds.yaml"] != after["thresholds.yaml"]
    assert file_digests(tmp_path)["test.sha256"] == "absent"


def test_results_give_dev_and_test_apart(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, {"pass_rate": {"min": 0.5, "req": "EK-01"}})
    _run(tmp_path, "--runs", "2", "--baseline", "devkit_evals.test_runner:always_right")
    text = _results(eval_dir)
    assert "## Split: dev (2 cases)" in text and "## Split: test (1 cases)" in text
    dev, test = text.split("## Split: dev")[1].split("## Split: test")
    assert "| pass_rate | EK-01 | >= 0.5 | 0.000 = 0 of 4" in dev
    assert "| pass_rate | EK-01 | >= 0.5 | 1.000 = 2 of 2" in test
    assert "| pass_rate | 1.000 = 4 of 4" in dev


def test_split_without_cases_for_a_metric_leaves_that_row_out(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    case_file = load_cases(eval_dir)

    def scorer(case: Case, output: object) -> CaseScore:
        counts = {"only_test": Count(1, 1)} if case.split == "test" else {}
        return CaseScore(True, (), counts)

    model = asyncio.run(run_task("model", always_right, scorer, case_file.cases, 1))
    found = split_results(model, None, case_file.cases, {"only_test": Threshold(req="EK-01", min=1.0)})
    assert [v.metric for v in found["test"].verdicts] == ["only_test"]
    assert found["test"].verdicts[0].status == "PASS"
    assert found["dev"].verdicts == ()


def test_a_threshold_that_fails_on_one_split_fails_the_run(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, {"pass_k": {"min": 0.3, "req": "EK-01"}})
    assert _run(tmp_path, "--runs", "1") == 1
    text = _results(eval_dir)
    assert "| pass_k | EK-01 | >= 0.3 | 0.333" in text.split("## Split: dev")[0]
    assert "- Overall: FAIL" in text
    assert "Failed thresholds: pass_k (dev)." in _notes_section(text)
