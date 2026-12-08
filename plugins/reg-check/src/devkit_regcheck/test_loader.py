"""RC-19 and RC-20: the loader runs in a child process; an import failure is ERROR, exit 2."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_regcheck.__main__ import check_app, main, summary_line
from devkit_regcheck.config import Config
from devkit_regcheck.core import Finding

LOADERS = Path(__file__).resolve().parents[2] / "tests/fixtures/loader"
APP = "app"


def _setup(repo: Path, loader: str, paths: str = "") -> Path:
    shutil.copytree(LOADERS, repo / "loader")
    toml = repo / "devkit.toml"
    text = toml.read_text().replace('"demo_gate.models:load"', f'"{loader}"')
    toml.write_text(text.replace("[regcheck]\n", f"[regcheck]\n{paths}"))
    return repo


def _gdpr06(repo: Path) -> Finding:
    return next(f for f in check_app(Config.for_root(repo), APP, "gdpr") if f.rule == "GDPR-06")


@pytest.mark.req("RC-19")
def test_loader_good_module_on_loader_paths_passes(repo: Path) -> None:
    _setup(repo, "loader_good:load", 'loader_paths = ["loader/good"]\n')
    assert _gdpr06(repo).status == "PASS"


@pytest.mark.req("RC-19")
def test_loader_without_loader_paths_uses_code_dirs(repo: Path) -> None:
    assert _gdpr06(repo).status == "PASS"


@pytest.mark.req("RC-19")
def test_loader_import_error_gives_error_not_a_false_fail(repo: Path) -> None:
    _setup(repo, "loader_bad_import:load", 'loader_paths = ["loader/bad_import"]\n')
    found = _gdpr06(repo)
    assert found.status == "ERROR" and "loader not importable" in found.detail


@pytest.mark.req("RC-19")
def test_loader_missing_function_gives_error(repo: Path) -> None:
    _setup(repo, "loader_good:nothing", 'loader_paths = ["loader/good"]\n')
    assert _gdpr06(repo).status == "ERROR"


@pytest.mark.req("RC-19")
def test_loader_missing_module_gives_error(repo: Path) -> None:
    _setup(repo, "no_such_module_xyz:load")
    assert _gdpr06(repo).status == "ERROR"


@pytest.mark.req("RC-19")
def test_loader_error_on_the_file_stays_fail(repo: Path) -> None:
    _setup(repo, "loader_bad_file:load", 'loader_paths = ["loader/bad_file"]\n')
    found = _gdpr06(repo)
    assert found.status == "FAIL" and "no zdr" in found.detail


@pytest.mark.req("RC-20")
def test_error_exits_2_before_fail_and_the_summary_counts_it(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _setup(repo, "loader_bad_import:load", 'loader_paths = ["loader/bad_import"]\n')
    (repo / "models.yaml").write_text("pairs: [oops\n")
    code = main(["--reg", "gdpr", "--app", APP, "--root", str(repo)])
    out = capsys.readouterr().out
    assert code == 2 and "ERROR" in out.splitlines()[-1]


@pytest.mark.req("RC-20")
def test_error_summary_names_the_error_count() -> None:
    assert "ERROR 1" in summary_line({"ERROR": 1, "PASS": 3})
