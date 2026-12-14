from __future__ import annotations

import sys
from pathlib import Path

import pytest

from devkit_privacy import check

pytestmark = pytest.mark.req("R5-S4")
SUMMARY = "regcheck: FAIL 0, PASS 3, REVIEW 1; no violations found by these 4 checks."


def plugin(base: Path, name: str) -> Path:
    (base / name / "src").mkdir(parents=True)
    return base / name


def test_the_repo_layout_finds_the_sibling_plugin_source(tmp_path: Path) -> None:
    own = plugin(tmp_path / "plugins", "pii-guard")
    other = plugin(tmp_path / "plugins", "reg-check")
    assert check.sibling_src(own, "reg-check") == other / "src"


def test_the_cache_layout_finds_the_highest_version_of_the_sibling(tmp_path: Path) -> None:
    market = tmp_path / "cache/market"
    own = plugin(market / "pii-guard", "1.0.0")
    for version in ("0.9.0", "0.10.0", "0.2.1"):
        plugin(market / "reg-check", version)
    (market / "reg-check/0.11.0").mkdir()
    assert check.sibling_src(own, "reg-check") == market / "reg-check/0.10.0/src"


def test_no_sibling_gives_none(tmp_path: Path) -> None:
    own = plugin(tmp_path / "cache/market/pii-guard", "1.0.0")
    assert check.sibling_src(own, "reg-check") is None


def test_the_installed_plugin_root_is_the_folder_above_src() -> None:
    assert (check.plugin_root() / "src/devkit_privacy/check.py").is_file()


def project(tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["app"]\n')
    (tmp_path / "app/spec").mkdir(parents=True)
    (tmp_path / "app/spec/regulations.yaml").write_text("regulations: []\n")
    return tmp_path


def run_main(root: Path, found: Path | None, calls: list[list[str]]) -> int:
    def run(argv: list[str], cwd: Path) -> tuple[int, str]:
        calls.append(argv)
        return (0, SUMMARY) if argv[0] == sys.executable else (0, "")

    return check.main(
        ["--root", str(root)],
        run=run,
        has_tool=lambda _n: False,
        has_module=lambda _n: False,
        find_regcheck=lambda: found,
    )


def test_an_installed_sibling_runs_the_gdpr_step_from_its_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[list[str]] = []
    src = tmp_path / "reg-check/src"
    assert run_main(project(tmp_path / "app-root"), src, calls) == 0
    assert "4 gdpr       PASS 3, REVIEW 1, FAIL 0" in capsys.readouterr().out
    reg = [c for c in calls if c[0] == sys.executable]
    assert reg == [check.regcheck_argv(src)]
    assert str(src) in reg[0] and reg[0][-4:] == ["--reg", "gdpr", "--app", "all"]


def test_no_module_and_no_sibling_keeps_the_skip_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[list[str]] = []
    assert run_main(project(tmp_path), None, calls) == 0
    assert "4 gdpr       skipped: reg-check not installed" in capsys.readouterr().out
    assert [c for c in calls if c[0] == sys.executable] == []


def test_the_module_form_needs_no_path(tmp_path: Path) -> None:
    assert check.regcheck_argv(None) == [sys.executable, "-m", "devkit_regcheck", "--reg", "gdpr", "--app", "all"]


def test_the_path_form_runs_the_package_of_that_source_folder(tmp_path: Path) -> None:
    package = tmp_path / "src/devkit_regcheck"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "__main__.py").write_text("import sys\nprint(' '.join(sys.argv[1:]))\n")
    code, text = check.run_command(check.regcheck_argv(tmp_path / "src"), tmp_path)
    assert (code, text.strip()) == (0, "--reg gdpr --app all")
