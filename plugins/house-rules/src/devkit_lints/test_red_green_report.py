from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from devkit_lints import red_green_report
from devkit_lints.red_green_record import FAILED, PASSED, Recorder

pytestmark = pytest.mark.req("R5-S5")
ROOT = Path(__file__).resolve().parents[4]
EXAMPLE = ROOT / "plugins/house-rules/skills/build-step/examples/record.md"
REQ = "CALC-M1"


class StepClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(minutes=1)
        return self.now


def record(root: Path, clock: StepClock, test: str, result: str, req: str = REQ) -> None:
    recorder = Recorder(root / "out/red-green.jsonl", clock)
    recorder.observe(test, req, result)
    recorder.write()


def report(root: Path, *extra: str) -> int:
    return red_green_report.main(["--root", str(root), *extra])


def test_red_then_green_prints_both_lines_and_exits_0(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clock = StepClock()
    record(tmp_path, clock, "t/test_a.py::test_one", FAILED)
    record(tmp_path, clock, "t/test_a.py::test_one", PASSED)
    assert report(tmp_path, "--req", REQ) == 0
    assert capsys.readouterr().out.splitlines() == [
        "RED   t/test_a.py::test_one: failed at 2026-01-01T09:01:00+00:00",
        "GREEN t/test_a.py::test_one: passed at 2026-01-01T09:02:00+00:00",
        f"red-green: {REQ} 1 tests, all red then green",
    ]


def test_a_test_that_never_failed_exits_1_and_is_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clock = StepClock()
    record(tmp_path, clock, "t/test_a.py::test_new", PASSED)
    assert report(tmp_path, "--req", REQ) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "MISSING t/test_a.py::test_new: no red run"
    assert out[-1] == f"red-green: {REQ} 1 tests, 1 without a red then green pair"


def test_one_good_and_one_bad_test_exit_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clock = StepClock()
    record(tmp_path, clock, "t/test_a.py::test_a", FAILED)
    record(tmp_path, clock, "t/test_a.py::test_a", PASSED)
    record(tmp_path, clock, "t/test_a.py::test_b", FAILED)
    assert report(tmp_path, "--req", REQ) == 1
    out = capsys.readouterr().out
    assert "MISSING t/test_a.py::test_b: no green run" in out
    assert "GREEN t/test_a.py::test_a" in out


def test_other_requirements_are_ignored(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record(tmp_path, StepClock(), "t/test_a.py::test_x", FAILED, req="OTHER-M1")
    assert report(tmp_path, "--req", REQ) == 1
    assert capsys.readouterr().out == f"red-green: no test with requirement {REQ} in out/red-green.jsonl\n"


def test_stage_red_prints_red_lines_of_failing_tests(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record(tmp_path, StepClock(), "t/test_a.py::test_one", FAILED)
    assert report(tmp_path, "--req", REQ, "--stage", "red") == 0
    assert capsys.readouterr().out.splitlines() == [
        "RED   t/test_a.py::test_one: failed at 2026-01-01T09:01:00+00:00",
        f"red-green: {REQ} 1 tests failing",
    ]


def test_stage_red_exits_1_when_no_test_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record(tmp_path, StepClock(), "t/test_a.py::test_one", PASSED)
    assert report(tmp_path, "--req", REQ, "--stage", "red") == 1
    assert capsys.readouterr().out == f"red-green: {REQ} has no failing test\n"


def test_missing_record_file_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert report(tmp_path, "--req", REQ) == 1
    assert "no test with requirement" in capsys.readouterr().out


def test_broken_record_file_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "out").mkdir()
    (tmp_path / "out/red-green.jsonl").write_text("{not json\n")
    assert report(tmp_path, "--req", REQ) == 2
    assert "red-green:" in capsys.readouterr().err


def test_record_path_outside_the_root_is_shown_as_given(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tmp_path / "app"
    root.mkdir()
    outside = tmp_path / "elsewhere/red-green.jsonl"
    (root / "devkit.toml").write_text(f'[evidence]\nred_green = "{outside}"\n')
    assert report(root, "--req", REQ) == 1
    assert capsys.readouterr().out == f"red-green: no test with requirement {REQ} in {outside}\n"


def test_a_record_without_a_test_exits_2_with_file_and_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "out").mkdir()
    path = tmp_path / "out/red-green.jsonl"
    path.write_text('\n{"req": "X"}\n')
    assert report(tmp_path, "--req", REQ) == 2
    assert capsys.readouterr().err == f"red-green: {path}:2: record has no 'test' field\n"


def test_bad_setting_exits_2(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text("[evidence]\nred_green = 4\n")
    assert report(tmp_path, "--req", REQ) == 2


def test_record_example_equals_the_command_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clock = StepClock()
    name = "src/calc/tests/test_total.py::test_total_prints_the_sum_in_cents"
    record(tmp_path, clock, name, FAILED, req="REQ-1")
    record(tmp_path, clock, name, PASSED, req="REQ-1")
    code = report(tmp_path, "--req", "REQ-1")
    output = capsys.readouterr().out.rstrip("\n")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
