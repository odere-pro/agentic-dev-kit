from __future__ import annotations

import sys

import pytest

from devkit_lints import time_budget

pytestmark = pytest.mark.req("HR-38")
PASS = [sys.executable, "-c", "pass"]


def test_a_command_under_both_budgets_exits_0_and_prints_both_times(capsys: pytest.CaptureFixture[str]) -> None:
    assert time_budget.main(["--cpu", "60", "--wall", "60", "--label", "unit", "--", *PASS]) == 0
    out = capsys.readouterr().out
    assert out.startswith("unit: cpu ")
    assert "(budget 60s)" in out
    assert "(ceiling 60s)" in out


def test_the_exit_code_of_a_failed_command_wins(capsys: pytest.CaptureFixture[str]) -> None:
    code = time_budget.main(["--cpu", "60", "--wall", "60", "--", sys.executable, "-c", "raise SystemExit(3)"])
    assert code == 3
    assert "over" not in capsys.readouterr().out


def test_cpu_of_child_processes_counts() -> None:
    work = "sum(i * i for i in range(3_000_000))"
    used = time_budget.measure(
        [sys.executable, "-c", f"import subprocess, sys; subprocess.run([sys.executable, '-c', '{work}'])"]
    )
    assert used.code == 0
    assert used.cpu > 0.05
    assert used.wall > 0


def test_cpu_over_the_budget_fails_and_names_the_budget() -> None:
    verdict = time_budget.judge(time_budget.Usage(code=0, cpu=181.0, wall=30.0), cpu_budget=180, wall_ceiling=120)
    assert verdict == (1, "FAIL: cpu 181.0s is over the budget of 180s")


def test_wall_over_the_ceiling_fails_even_when_cpu_is_low() -> None:
    verdict = time_budget.judge(time_budget.Usage(code=0, cpu=5.0, wall=121.0), cpu_budget=180, wall_ceiling=120)
    assert verdict == (1, "FAIL: wall 121.0s is over the ceiling of 120s")


def test_the_budgets_are_inclusive() -> None:
    verdict = time_budget.judge(time_budget.Usage(code=0, cpu=180.0, wall=120.0), cpu_budget=180, wall_ceiling=120)
    assert verdict == (0, "")


@pytest.mark.parametrize(
    "argv",
    [
        ["--cpu", "60", "--wall", "60"],
        ["--cpu", "60", "--wall", "60", "--"],
        ["--cpu", "-1", "--wall", "60", "--", "true"],
        ["--cpu", "60", "--wall", "0", "--", "true"],
    ],
    ids=["no-command", "empty-command", "negative-cpu", "zero-wall"],
)
def test_bad_input_exits_2(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        time_budget.main(argv)
    assert raised.value.code == 2
    assert "time_budget" in capsys.readouterr().err


def test_a_missing_program_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert time_budget.main(["--cpu", "60", "--wall", "60", "--", "no-such-program-xyz"]) == 2
    assert "no-such-program-xyz" in capsys.readouterr().err
