from __future__ import annotations

import asyncio
import itertools
import json
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from devkit_evals.calls import CallStat, Traced, traced
from devkit_evals.cases import Case, EvalError, load_thresholds
from devkit_evals.labels import main as labels_main
from devkit_evals.run import main as run_main
from devkit_evals.runner import EvalPlan, RunInfo, run_eval

pytestmark = pytest.mark.req("EK-01")

APP = "demo-app"
NOW = datetime(2026, 12, 2, 9, 30, tzinfo=UTC)
WRONG = {"c2": {"ecg": "present"}, "c3": {"ecg": "present", "labs": "missing"}}
FLAKY_CALLS: Counter[str] = Counter()


def _case(case_id: str, split: str, ecg: str, labs: str, sample: bool = True) -> dict[str, object]:
    return {"id": case_id, "tags": ["t"], "split": split, "expected": {"ecg": ecg, "labs": labs}, "sample": sample}


def _write_app(
    root: Path,
    thresholds: dict[str, object] | None = None,
    sample: bool = True,
    second: dict[str, dict[str, str]] | None = None,
) -> Path:
    eval_dir = root / APP / "eval"
    eval_dir.mkdir(parents=True)
    cases = [_case("c3", "dev", "missing", "present", sample), _case("c1", "test", "present", "present", sample)]
    cases.append(_case("c2", "dev", "missing", "missing", sample))
    for case in cases:
        if second and case["id"] in second:
            case["second"] = second[str(case["id"])]
    doc = {"schema": "demo-cases", "version": 1, "cases": cases}
    (eval_dir / "cases.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    metrics = thresholds or {"pass_k": {"min": 0.3, "req": "EK-01"}, "elements": {"min": 0.5, "req": "EK-01"}}
    bars = {"schema": "demo-thresholds", "version": 1, "metrics": metrics}
    (eval_dir / "thresholds.yaml").write_text(yaml.safe_dump(bars), encoding="utf-8")
    assert labels_main(["freeze", "--app", APP, "--root", str(root)]) == 0
    return eval_dir


async def mostly_right(case: Case) -> object:
    return {**case.expected, **WRONG.get(case.id, {})}


async def always_right(case: Case) -> object:
    return dict(case.expected)


async def flaky(case: Case) -> object:
    FLAKY_CALLS[case.id] += 1
    if case.id == "c2" and FLAKY_CALLS[case.id] == 3:
        return {}
    return dict(case.expected)


@dataclass(frozen=True)
class FakeUsage:
    model: str
    degraded: bool
    latency_ms: int
    input_tokens: int
    output_tokens: int


async def broken(case: Case) -> object:
    raise TimeoutError


async def via_gateway(case: Case) -> object:
    used = FakeUsage(model="local/fake", degraded=False, latency_ms=40, input_tokens=120, output_tokens=0)
    return traced(dict(case.expected), used, CallStat("local/fake", 80, 20, 60))


def _run(root: Path, *extra: str, task: str = "mostly_right") -> int:
    given = () if "--model" in extra else ("--model", "local/fake")
    argv = ["--app", APP, "--root", str(root), "--task", f"devkit_evals.test_runner:{task}", *given, *extra]
    ticks = itertools.count()
    return run_main(argv, now=NOW, timer=lambda: float(next(ticks)))


def _results(eval_dir: Path, name: str = "RESULTS.sample.md") -> str:
    return (eval_dir / name).read_text(encoding="utf-8")


def test_run_records_the_given_entry_point_command_and_names_wilson(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "2", "--command", "make eval APP=demo RUNS=2") == 0
    text = _results(eval_dir)
    assert "- Command: `make eval APP=demo RUNS=2`" in text
    assert "Wilson score interval" in text


def test_run_writes_results_with_counts_facts_and_every_miss(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    code = _run(tmp_path, "--runs", "2", "--model", "local/fake", "--route", "local", "--prompt-version", "extract@v1")
    text = _results(eval_dir)
    assert code == 0
    assert "- Date: 2026-12-02T09:30:00+00:00" in text
    assert "- Model: local/fake" in text and "- Route: local" in text and "- Prompt version: extract@v1" in text
    assert "--runs 2" in text
    assert "Cases that pass in all 2 runs: 1 of 3 (95% CI" in text
    assert "| elements | EK-01 | >= 0.5 | 0.500 = 6 of 12" in text
    miss_rows = [line for line in text.splitlines() if line.startswith(("| c2 |", "| c3 |"))]
    assert len(miss_rows) == 6
    assert "| c3 | dev | 2 | labs: expected 'present', got 'missing' |" in text
    assert "Sample cases: 3." in text


def test_threshold_failure_shows_fail_and_exits_one(tmp_path: Path) -> None:
    eval_dir = _write_app(
        tmp_path, {"pass_rate": {"min": 0.9, "req": "EK-01"}, "p95_latency_s": {"report": True, "req": "EK-02"}}
    )
    code = _run(tmp_path, "--runs", "1")
    text = _results(eval_dir)
    assert code == 1
    assert "| pass_rate | EK-01 | >= 0.9 | 0.333 = 1 of 3" in text and "| FAIL |" in text
    assert "| p95_latency_s | EK-02 | report |" in text
    assert "- Overall: FAIL" in text


def test_metric_without_data_counts_as_failure(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, {"recall_missing": {"min": 0.9, "req": "EK-01"}})
    assert _run(tmp_path, "--runs", "1", task="always_right") == 1
    assert "| recall_missing | EK-01 | >= 0.9 | no data | NO DATA |" in _results(eval_dir)


def test_changed_held_out_case_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    eval_dir = _write_app(tmp_path)
    path = eval_dir / "cases.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("split: test", "split: dev"), encoding="utf-8")
    code = _run(tmp_path, "--runs", "1")
    assert code == 2
    assert "held-out test cases changed" in capsys.readouterr().err
    assert not (eval_dir / "RESULTS.md").exists()
    assert not (eval_dir / "RESULTS.sample.md").exists()


def test_missing_freeze_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    eval_dir = _write_app(tmp_path)
    (eval_dir / "test.sha256").unlink()
    assert _run(tmp_path, "--runs", "1") == 2
    assert "test.sha256: missing" in capsys.readouterr().err


def test_dev_edit_keeps_the_freeze(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    path = eval_dir / "cases.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("id: c3", "id: c4"), encoding="utf-8")
    assert _run(tmp_path, "--runs", "1", task="always_right") == 0


def test_flaky_task_gives_pass_k_below_one(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    FLAKY_CALLS.clear()
    _run(tmp_path, "--runs", "5", task="flaky")
    text = _results(eval_dir)
    assert "- pass^5: 0.667" in text
    assert "Cases that pass in all 5 runs: 2 of 3" in text
    assert "| c2 | dev | 3 |" in text


def test_baseline_is_compared_and_its_misses_listed(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    _run(tmp_path, "--runs", "1", "--baseline", "devkit_evals.test_runner:always_right")
    text = _results(eval_dir)
    assert "| elements | 1.000 = 6 of 6 (95% CI" in text and "| 0.500 = 3 of 6 (95% CI" in text
    assert "## Misses: baseline\n\nNo misses." in text


def test_task_error_is_a_miss_not_a_crash(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1", task="broken") == 1
    text = _results(eval_dir)
    assert "- Task errors: 3 of 3 calls" in text
    assert "| c1 | test | 1 | task error: TimeoutError |" in text


def test_same_input_writes_the_same_results(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    _run(tmp_path, "--runs", "2")
    first = _results(eval_dir)
    _run(tmp_path, "--runs", "2")
    assert _results(eval_dir) == first


def test_bad_task_ref_and_bad_runs_stop_before_running(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1", task="no_such_task") == 2
    assert _run(tmp_path, "--runs", "0") == 2
    err = capsys.readouterr().err
    assert "cannot import" in err and "--runs must be 1 or more" in err


def test_threshold_needs_exactly_one_bound(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, {"x": {"min": 0.1, "max": 0.9, "req": "EK-01"}})
    with pytest.raises(EvalError, match="exactly one of min or max"):
        load_thresholds(eval_dir)


def test_fake_clock_gives_p95_latency(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    ticks = iter(float(n) for n in range(100))
    info = RunInfo(APP, NOW, "m", "r", "p", "cmd", 1)
    plan = EvalPlan(eval_dir, info, always_right, timer=lambda: next(ticks))
    report = asyncio.run(run_eval(plan))
    assert report.model.metrics["p95_latency_s"].value == 1.0


def test_sample_only_run_never_writes_results_md(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    eval_dir = _write_app(tmp_path)
    assert _run(tmp_path, "--runs", "1", task="always_right") == 0
    assert not (eval_dir / "RESULTS.md").exists()
    assert "Sample cases: 3. These prove the pipeline only." in _results(eval_dir)
    assert (eval_dir / "calls.sample.jsonl").exists() and not (eval_dir / "calls.jsonl").exists()
    assert "RESULTS.sample.md" in capsys.readouterr().out


def test_real_run_writes_results_md_and_no_sample_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--runs", "1", task="always_right") == 0
    text = _results(eval_dir, "RESULTS.md")
    assert not (eval_dir / "RESULTS.sample.md").exists()
    assert "Sample cases" not in text
    assert "RESULTS.md" in capsys.readouterr().out


def test_second_label_set_reports_kappa_with_n(tmp_path: Path) -> None:
    second = {"c1": {"ecg": "present", "labs": "present"}, "c2": {"ecg": "present", "labs": "missing"}}
    eval_dir = _write_app(tmp_path, second=second)
    _run(tmp_path, "--runs", "1", task="always_right")
    text = _results(eval_dir)
    assert "- Cohen's kappa, owner vs second labeller: 0.500" in text
    assert "- n: 4 elements in 2 cases" in text


def test_no_second_label_set_says_kappa_not_computed(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path)
    _run(tmp_path, "--runs", "1", task="always_right")
    assert "No second label set; kappa not computed." in _results(eval_dir)


def test_traced_calls_land_in_calls_file_without_text(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    assert _run(tmp_path, "--runs", "2", task="via_gateway") == 0
    lines = (eval_dir / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    assert len(rows) == 12
    assert rows[0] == {
        "task": "model",
        "case_id": "c1",
        "run": 1,
        "model": "local/fake",
        "input_tokens": 120,
        "output_tokens": 0,
        "latency_ms": 40,
        "degraded": False,
    }
    assert {r["latency_ms"] for r in rows} == {40, 60}
    assert "present" not in "".join(lines) and "missing" not in "".join(lines)


def test_traced_output_is_unwrapped_for_the_scorer(tmp_path: Path) -> None:
    eval_dir = _write_app(tmp_path, sample=False)
    info = RunInfo(APP, NOW, "m", "r", "p", "cmd", 1)

    async def wrapped(case: Case) -> object:
        return Traced(dict(case.expected))

    report = asyncio.run(run_eval(EvalPlan(eval_dir, info, wrapped)))
    assert report.model.cases_all_pass == 3
    assert (eval_dir / "calls.jsonl").read_text(encoding="utf-8") == ""
