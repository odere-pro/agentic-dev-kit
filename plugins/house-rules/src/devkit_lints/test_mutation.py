"""Tests for the mutation score gate. A fake runner stands in for mutmut, so no mutant runs."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from devkit_lints import mutation

pytestmark = pytest.mark.req("HR-20")

TODAY = date(2026, 12, 8)
DIFF = "--- a.py\n+++ a.py\n@@ -1 +1 @@\n-    flag = False\n+    flag = True\n"


def make_repo(tmp_path: Path, threshold: int, target: int = 90) -> Path:
    (tmp_path / "devkit.toml").write_text(f"[mutation]\nthreshold = {threshold}\ntarget = {target}\n")
    app = tmp_path / "app"
    (app / "docs").mkdir(parents=True)
    (app / "pyproject.toml").write_text("[tool.mutmut]\nsource_paths = []\n")
    return tmp_path


def fake_runner(root: Path, killed: int, survived: int, stage: str = "out/mutate") -> mutation.Runner:
    def run(args: list[str], cwd: Path) -> str:
        if args[0] == "export-cicd-stats":
            stats = root / stage / cwd.name
            stats.mkdir(parents=True, exist_ok=True)
            (stats / mutation.STATS_NAME).write_text(json.dumps({"killed": killed, "survived": survived}))
        if args[0] == "results":
            return "".join(f"    pkg.rules.x_f__mutmut_{n}: survived\n" for n in range(survived))
        if args[0] == "show":
            return DIFF
        return ""

    return run


def test_score_below_the_threshold_exits_1(tmp_path: Path) -> None:
    root = make_repo(tmp_path, threshold=80)
    code = mutation.mutate(root, "app", TODAY, fake_runner(root, killed=7, survived=3))
    assert code == 1


def test_score_at_the_threshold_exits_0(tmp_path: Path) -> None:
    root = make_repo(tmp_path, threshold=80)
    code = mutation.mutate(root, "app", TODAY, fake_runner(root, killed=8, survived=2))
    assert code == 0


def test_threshold_from_regkit_toml_changes_the_exit_code(tmp_path: Path) -> None:
    codes = []
    for name, threshold in (("low", 70), ("high", 90)):
        folder = tmp_path / name
        folder.mkdir()
        root = make_repo(folder, threshold=threshold)
        codes.append(mutation.mutate(root, "app", TODAY, fake_runner(root, killed=8, survived=2)))
    assert codes == [0, 1]


def test_the_target_is_reported_and_never_sets_the_exit_code(tmp_path: Path) -> None:
    root = make_repo(tmp_path, threshold=80, target=100)
    code = mutation.mutate(root, "app", TODAY, fake_runner(root, killed=9, survived=1))
    assert code == 0
    assert "not met" in (root / "app/docs/mutation.md").read_text()


def test_report_holds_score_date_and_one_line_per_survivor(tmp_path: Path) -> None:
    root = make_repo(tmp_path, threshold=80)
    mutation.mutate(root, "app", TODAY, fake_runner(root, killed=8, survived=2))
    report = (root / "app/docs/mutation.md").read_text()
    assert "80.0 percent" in report
    assert "2026-12-08" in report
    assert len([ln for ln in report.splitlines() if ln.startswith("- `pkg.")]) == 2
    assert "`flag = False` became `flag = True`" in report


def test_threshold_out_of_range_is_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text("[mutation]\nthreshold = 120\ntarget = 90\n")
    with pytest.raises(mutation.MutationError):
        mutation.load_settings(tmp_path)


def test_app_without_mutmut_config_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path, threshold=80)
    (root / "app/pyproject.toml").write_text("[project]\n")
    assert mutation.main(["--app", "app", "--root", str(root)]) == 2
    assert "no [tool.mutmut]" in capsys.readouterr().err


def test_missing_mutation_table_uses_the_defaults(tmp_path: Path) -> None:
    assert mutation.load_settings(tmp_path).limits == mutation.Thresholds(80.0, 90.0)


@pytest.mark.parametrize("key", ["threshold", "target"])
@pytest.mark.parametrize("value", ["-1", "101"])
def test_value_outside_0_to_100_exits_2_and_names_the_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], key: str, value: str
) -> None:
    root = make_repo(tmp_path, threshold=80)
    (root / "devkit.toml").write_text(f"[mutation]\n{key} = {value}\n")
    assert mutation.main(["--app", "app", "--root", str(root)]) == 2
    assert key in capsys.readouterr().err


def test_report_and_stage_paths_come_from_the_config(tmp_path: Path) -> None:
    root = make_repo(tmp_path, threshold=80)
    (root / "keep.txt").write_text("x")
    (root / "devkit.toml").write_text(
        '[mutation]\nreport = "pages/{app}.md"\nstage = "work/mut"\nstage_files = ["keep.txt"]\n'
    )
    code = mutation.mutate(root, "app", TODAY, fake_runner(root, killed=9, survived=1, stage="work/mut"))
    assert code == 0
    assert (root / "pages" / "app.md").is_file()
    assert (root / "work" / "mut" / "keep.txt").is_file()


def test_wrong_type_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path, threshold=80)
    (root / "devkit.toml").write_text("[mutation]\nreport = 4\n")
    assert mutation.main(["--app", "app", "--root", str(root)]) == 2
    assert "report" in capsys.readouterr().err


def test_below_the_target_prints_a_warning_and_exits_0(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path, threshold=80, target=95)
    code = mutation.mutate(root, "app", TODAY, fake_runner(root, killed=9, survived=1))
    assert code == 0
    assert "warning" in capsys.readouterr().out


def test_the_gate_runs_with_the_network_closed(tmp_path: Path) -> None:
    import socket

    from pytest_socket import SocketBlockedError, disable_socket, enable_socket

    root = make_repo(tmp_path, threshold=80)
    disable_socket()
    try:
        with pytest.raises(SocketBlockedError):
            socket.socket()
        assert mutation.mutate(root, "app", date(2026, 1, 1), fake_runner(root, 9, 1)) == 0
    finally:
        enable_socket()
