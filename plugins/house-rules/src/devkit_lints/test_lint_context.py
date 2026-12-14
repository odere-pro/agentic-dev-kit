from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_lints.lint_context import lint, main
from devkit_lints.settings import ConfigError, context_table

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "context" / "good"
TABLE = (
    "## Context layers\n\n| Layer | What | Where | When |\n|---|---|---|---|\n"
    "| L0 | a | `AGENTS.md` | b |\n| L1 | a | the hook | b |\n| L2 | a | `src/x/AGENTS.md` | b |\n"
    "| L3 | a | `docs/*.md` | b |\n| L4 | a | the skills | b |\n"
)


def tree(tmp_path: Path, agents: str, config: str = "[context]\n") -> Path:
    (tmp_path / "devkit.toml").write_text(config, encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(agents, encoding="utf-8")
    return tmp_path


def codes(root: Path) -> list[str]:
    return [f"{p.where} {p.code}" for p in lint(root)]


@pytest.mark.req("CS-04")
def test_lint_context_passes_the_good_fixture(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(GOOD)]) == 0
    assert capsys.readouterr().out == "lint-context: 0 problems in 4 AGENTS.md files\n"


@pytest.mark.req("CS-04")
def test_lint_context_is_off_without_the_table(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tree(tmp_path, "# Root\n", config="")
    assert main(["--root", str(tmp_path)]) == 0
    assert "off" in capsys.readouterr().out


@pytest.mark.req("CS-04")
@pytest.mark.parametrize(
    "agents",
    ["# Root\n", TABLE.replace("| L1 |", "| L9 |"), "## Context layers\n\nNo table.\n"],
)
def test_lint_context_finds_a_missing_or_wrong_layer_table(tmp_path: Path, agents: str) -> None:
    assert codes(tree(tmp_path, agents)) == ["AGENTS.md CX-01"]


@pytest.mark.req("CS-04")
def test_lint_context_finds_a_missing_root_and_a_table_without_where(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text("[context]\n", encoding="utf-8")
    assert codes(tmp_path) == ["AGENTS.md CX-01"]
    assert codes(tree(tmp_path, TABLE.replace("| Where |", "| Path |"))) == ["AGENTS.md CX-01"]


@pytest.mark.req("CS-06")
def test_lint_context_finds_a_where_path_that_does_not_exist(tmp_path: Path) -> None:
    root = tree(tmp_path, TABLE)
    found = lint(root)
    assert [(p.code, p.text) for p in found] == [
        ("CX-02", "the Where path 'docs/*.md' does not exist"),
        ("CX-02", "the Where path 'src/x/AGENTS.md' does not exist"),
    ]
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("# A\n", encoding="utf-8")
    assert [p.text for p in lint(root)] == ["the Where path 'src/x/AGENTS.md' does not exist"]


@pytest.mark.req("CS-05")
def test_lint_context_finds_long_agents_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = tree(tmp_path, TABLE + "x\n" * 5, "[context]\nmax_root_lines = 10\nmax_folder_lines = 2\n")
    shutil.copytree(GOOD / "src", root / "src")
    (root / "src" / "x").mkdir()
    (root / "src" / "x" / "AGENTS.md").write_text("a\nb\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("# A\n", encoding="utf-8")
    found = codes(root)
    assert found[0] == "AGENTS.md CX-03"
    assert "src/AGENTS.md CX-04" in found and "src/x/AGENTS.md CX-04" not in found
    assert main(["--root", str(root)]) == 1
    assert "CX-03 14 lines, more than max_root_lines 10" in capsys.readouterr().out


@pytest.mark.req("CS-05")
@pytest.mark.parametrize("body", ["[context]\nmax_root_lines = 0\n", '[context]\nmax_pack_lines = "x"\n'])
def test_bad_context_settings_name_the_key(tmp_path: Path, body: str, capsys: pytest.CaptureFixture[str]) -> None:
    tree(tmp_path, TABLE, body)
    with pytest.raises(ConfigError, match=r"max_(root|pack)_lines"):
        context_table(tmp_path)
    assert main(["--root", str(tmp_path)]) == 2
    assert "lint-context: devkit.toml [context]" in capsys.readouterr().err


@pytest.mark.req("CS-05")
def test_lint_context_exits_2_for_an_unreadable_agents_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tree(tmp_path, TABLE)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "AGENTS.md").symlink_to(tmp_path / "none.md")
    assert main(["--root", str(tmp_path)]) == 2
    assert "cannot be read" in capsys.readouterr().err
