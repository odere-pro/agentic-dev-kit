from __future__ import annotations

from datetime import UTC, datetime

import pytest

from devkit_evals.cases import Case, Threshold
from devkit_evals.report import render, results_name
from devkit_evals.runner import CaseRun, EvalReport, MetricValue, RunInfo, TaskResult, Verdict

pytestmark = pytest.mark.req("SO-07")

INFO = RunInfo(
    "app", datetime(2026, 12, 13, tzinfo=UTC), "m", "local", "v1", "make eval", 1, chain=2, models=("a", "b")
)
CASES = (
    Case("c1", ("t",), "test", {"k": "v"}, sample=True),
    Case("c2", ("t",), "dev", {"k": "v"}),
)


def _result(name: str, passed: bool) -> TaskResult:
    runs = ((CaseRun("c1", 0, True, (), {}, 0.1), CaseRun("c2", 0, passed, ("k | wrong",), {}, 0.1)),)
    return TaskResult(name, ("c1", "c2"), runs, {"pass_k": MetricValue(0.5), "recall": MetricValue(0.5, 1, 2)})


@pytest.mark.parametrize(
    ("sample", "chain", "want"),
    [(False, None, "RESULTS.md"), (True, None, "RESULTS.sample.md"), (False, 3, "RESULTS.chain-3.md")],
)
def test_the_results_file_name_shows_sample_and_chain(sample: bool, chain: int | None, want: str) -> None:
    assert results_name(sample, chain) == want


def test_the_page_shows_header_thresholds_baseline_and_misses() -> None:
    verdicts = (
        Verdict("recall", Threshold("EK-01", min=0.9), MetricValue(0.5, 1, 2), "FAIL"),
        Verdict("cost", Threshold("EK-02", report=True), None, "REPORT"),
    )
    report = EvalReport(INFO, _result("model", False), _result("baseline", True), verdicts)
    page = render(report, CASES)
    assert "- Chain: 2 (a, b)" in page and "- Overall: FAIL" in page
    assert "- Sample cases: 1. These prove the pipeline only." in page
    assert "| recall | EK-01 | >= 0.9 | 0.500 = 1 of 2 (95% CI" in page
    assert "| cost | EK-02 | report | no data | REPORT |" in page
    assert "| c2 | dev | 0 | k \\| wrong |" in page
    assert "## Misses: baseline\n\nNo misses." in page
    assert "No second label set; kappa not computed." in page
