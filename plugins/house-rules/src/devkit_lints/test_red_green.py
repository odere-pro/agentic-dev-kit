from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from devkit_lints import red_green, red_green_record
from devkit_lints.red_green_record import FAILED, PASSED, Recorder, load, reading
from devkit_lints.settings import ConfigError

pytestmark = pytest.mark.req("HR-18")

TEST_ID = "pkg/test_a.py::test_one"
REQ_ID = "AB-M1"
PLUGIN_PATH = os.pathsep.join(sys.path)
ALLOWED_KEYS = {"test", "req", "before", "before_at", "after", "after_at"}


class StepClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(minutes=1)
        return self.now


def run_once(path: Path, clock: StepClock, result: str, test: str = TEST_ID) -> None:
    recorder = Recorder(path, clock)
    recorder.observe(test, REQ_ID, result)
    recorder.write()


def test_red_run_then_green_run_reads_as_red_then_green(tmp_path: Path) -> None:
    path, clock = tmp_path / "rg.jsonl", StepClock()
    run_once(path, clock, FAILED)
    run_once(path, clock, PASSED)
    record = load(path)[TEST_ID]
    assert (record.before, record.after) == (FAILED, PASSED)
    assert record.before_at != record.after_at
    assert reading(record) == "red then green"


def test_new_test_with_no_red_record_reads_as_no_red_run(tmp_path: Path) -> None:
    path, clock = tmp_path / "rg.jsonl", StepClock()
    run_once(path, clock, PASSED)
    record = load(path)[TEST_ID]
    assert record.before is None
    assert reading(record) == "no red run"
    assert reading(None) == "no red run"


def test_green_runs_after_the_pair_keep_the_red_record(tmp_path: Path) -> None:
    path, clock = tmp_path / "rg.jsonl", StepClock()
    for result in (FAILED, PASSED, PASSED):
        run_once(path, clock, result)
    assert reading(load(path)[TEST_ID]) == "red then green"


def test_file_holds_only_ids_requirement_ids_results_and_stamps(tmp_path: Path) -> None:
    path, clock = tmp_path / "rg.jsonl", StepClock()
    run_once(path, clock, FAILED)
    run_once(path, clock, PASSED)
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == 1
    assert set(rows[0]) == ALLOWED_KEYS
    assert rows[0]["req"] == REQ_ID
    assert rows[0]["before"] in {FAILED, PASSED, None}
    assert rows[0]["after"] in {FAILED, PASSED}
    for key in ("before_at", "after_at"):
        assert datetime.fromisoformat(rows[0][key]).tzinfo is not None


def test_a_failure_in_any_phase_counts_as_red(tmp_path: Path) -> None:
    recorder = Recorder(tmp_path / "rg.jsonl", StepClock())
    recorder.observe(TEST_ID, REQ_ID, FAILED)
    recorder.observe(TEST_ID, REQ_ID, PASSED)
    assert recorder.results[TEST_ID][1] == FAILED


def test_plugin_writes_nothing_without_it_and_a_file_with_it(tmp_path: Path) -> None:
    (tmp_path / "test_sample.py").write_text("def test_ok():\n    assert True\n")
    base = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(tmp_path)]
    env = {"PYTHONPATH": PLUGIN_PATH, "PATH": "/usr/bin:/bin"}
    plain = subprocess.run([*base, str(tmp_path)], cwd=tmp_path, env=env, capture_output=True, check=False)
    assert plain.returncode == 0
    assert not (tmp_path / "out" / "red-green.jsonl").exists()
    recorded = subprocess.run(
        [*base, "-p", "devkit_lints.red_green", str(tmp_path)], cwd=tmp_path, env=env, capture_output=True, check=False
    )
    assert recorded.returncode == 0
    assert len(load(tmp_path / "out" / "red-green.jsonl")) == 1


def test_record_file_path_comes_from_devkit_toml(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[evidence]\nred_green = "rec/rg.jsonl"\n')
    (tmp_path / "test_sample.py").write_text(
        "import pytest\n\n@pytest.mark.req('AB-M1')\ndef test_ok():\n    assert True\n"
    )
    base = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "devkit_lints.red_green"]
    env = {"PYTHONPATH": PLUGIN_PATH, "PATH": "/usr/bin:/bin"}
    done = subprocess.run(
        [*base, "--rootdir", str(tmp_path), str(tmp_path)], cwd=tmp_path, env=env, check=False, capture_output=True
    )
    assert done.returncode == 0
    (record,) = load(tmp_path / "rec" / "rg.jsonl").values()
    assert record.req == "AB-M1"
    assert datetime.fromisoformat(record.after_at).tzinfo is not None


def test_record_path_default_and_wrong_type(tmp_path: Path) -> None:
    assert red_green_record.record_path(tmp_path) == tmp_path / "out" / "red-green.jsonl"
    (tmp_path / "devkit.toml").write_text("[evidence]\nred_green = 4\n")
    with pytest.raises(ConfigError, match="red_green"):
        red_green_record.record_path(tmp_path)


def test_help_entry_prints_usage() -> None:
    env = {"PYTHONPATH": PLUGIN_PATH, "PATH": "/usr/bin:/bin"}
    done = subprocess.run(
        [sys.executable, "-m", "devkit_lints.red_green", "--help"], env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0
    assert "-p devkit_lints.red_green" in done.stdout


class FakeOutcome:
    def __init__(self, report: object) -> None:
        self.report = report

    def get_result(self) -> object:
        return self.report


def _report(when: str, outcome: str, props: list[tuple[str, object]] | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        when=when,
        failed=outcome == "failed",
        passed=outcome == "passed",
        nodeid=TEST_ID,
        user_properties=props if props is not None else [],
    )


def test_the_plugin_records_the_req_mark_and_the_result_in_process(tmp_path: Path) -> None:
    recorder = Recorder(tmp_path / "rg.jsonl", StepClock())
    plugin = red_green.RedGreenPlugin(recorder)
    report = _report("call", "passed")
    item = SimpleNamespace(iter_markers=lambda name: [SimpleNamespace(args=(REQ_ID,))])
    wrapper = plugin.pytest_runtest_makereport(item)  # type: ignore[arg-type]
    next(wrapper)
    with pytest.raises(StopIteration):
        wrapper.send(FakeOutcome(report))  # type: ignore[arg-type]
    assert report.user_properties == [("req", REQ_ID)]
    plugin.pytest_runtest_logreport(_report("setup", "passed"))  # type: ignore[arg-type]
    plugin.pytest_runtest_logreport(report)  # type: ignore[arg-type]
    plugin.pytest_sessionfinish(SimpleNamespace(config=SimpleNamespace(workerinput={})))  # type: ignore[arg-type]
    assert not (tmp_path / "rg.jsonl").exists()
    plugin.pytest_sessionfinish(SimpleNamespace(config=SimpleNamespace()))  # type: ignore[arg-type]
    (record,) = load(tmp_path / "rg.jsonl").values()
    assert (record.req, record.after) == (REQ_ID, PASSED)


def test_configure_registers_the_plugin_or_stops_on_a_bad_setting(tmp_path: Path) -> None:
    registered: list[str] = []
    manager = SimpleNamespace(register=lambda plugin, name: registered.append(name))
    config = SimpleNamespace(rootpath=tmp_path, pluginmanager=manager)
    red_green.pytest_configure(config)  # type: ignore[arg-type]
    assert registered == ["red-green-record"]
    (tmp_path / "devkit.toml").write_text("[evidence]\nred_green = 4\n")
    with pytest.raises(pytest.UsageError, match="red_green"):
        red_green.pytest_configure(config)  # type: ignore[arg-type]


def test_the_entry_point_returns_zero_and_the_clock_is_utc() -> None:
    assert red_green.main([]) == 0
    assert red_green_record.utc_now().tzinfo is UTC
    assert red_green.result_of(_report("call", "failed")) == FAILED  # type: ignore[arg-type]
