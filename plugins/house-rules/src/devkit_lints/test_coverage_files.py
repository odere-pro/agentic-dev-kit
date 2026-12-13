from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_lints import coverage_files

pytestmark = pytest.mark.req("SO-08")


def _report(tmp_path: Path, files: dict[str, float]) -> Path:
    data = {"files": {name: {"summary": {"percent_covered": value}} for name, value in files.items()}}
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_a_plugin_module_below_the_floor_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = _report(tmp_path, {"plugins/p/src/pkg/a.py": 79.5, "plugins/p/scripts/b.py": 80.0})
    assert coverage_files.main([str(path)]) == 1
    out = capsys.readouterr().out
    assert "plugins/p/src/pkg/a.py: CV-01 coverage 79.5% is below 80%" in out
    assert "b.py" not in out.splitlines()[0] and "1 modules below 80%" in out


def test_tests_fixtures_and_other_folders_do_not_count(tmp_path: Path) -> None:
    files = {
        "plugins/p/src/pkg/test_a.py": 10.0,
        "plugins/p/scripts/a_test.py": 10.0,
        "plugins/p/scripts/conftest.py": 10.0,
        "plugins/p/tests/fixtures/app/x.py": 10.0,
        "tools/other.py": 10.0,
    }
    assert coverage_files.main([str(_report(tmp_path, files))]) == 0


def test_the_floor_is_a_setting(tmp_path: Path) -> None:
    path = _report(tmp_path, {"plugins/p/src/pkg/a.py": 90.0})
    assert coverage_files.main([str(path), "--min", "95"]) == 1
    assert coverage_files.main([str(path), "--min", "90"]) == 0


@pytest.mark.parametrize("text", ["{}", '{"files": {"plugins/p/src/a.py": {}}}', "not json"])
def test_a_bad_report_is_an_error(tmp_path: Path, text: str) -> None:
    path = tmp_path / "coverage.json"
    path.write_text(text, encoding="utf-8")
    assert coverage_files.main([str(path)]) == 2


def test_a_missing_report_is_an_error(tmp_path: Path) -> None:
    assert coverage_files.main([str(tmp_path / "none.json")]) == 2
