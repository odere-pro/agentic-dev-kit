from __future__ import annotations

from pathlib import Path

import pytest

from devkit_tasks import cli, mode
from devkit_tasks.runners import system_git, system_run
from devkit_tasks.tasks import TaskError

pytestmark = pytest.mark.req("TB-39")


def _write(root: Path, text: str) -> None:
    (root / "devkit.toml").write_text(text, encoding="utf-8")


def _main(root: Path) -> int:
    return cli.main(["mode", "--root", str(root)], git=system_git, shell=system_run)


def test_no_config_file_gives_solo(tmp_path: Path) -> None:
    assert mode.read_mode(tmp_path)[0] == "solo"


def test_no_team_table_gives_solo(tmp_path: Path) -> None:
    _write(tmp_path, "[project]\napps = []\n")
    assert mode.read_mode(tmp_path)[0] == "solo"


@pytest.mark.parametrize("value", ["solo", "team", "role"])
def test_the_table_sets_the_mode(tmp_path: Path, value: str) -> None:
    _write(tmp_path, f'[team]\nmode = "{value}"\n')
    assert mode.read_mode(tmp_path) == (value, "devkit.toml [team] mode")


def test_the_command_prints_the_mode_and_its_source(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, '[team]\nmode = "team"\n')
    assert _main(tmp_path) == 0
    assert capsys.readouterr().out == "mode: team (devkit.toml [team] mode)\n"


def test_the_command_prints_the_default_without_a_setting(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _main(tmp_path) == 0
    assert capsys.readouterr().out.startswith("mode: solo (default")


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ('[team]\nmode = "all"\n', "must be one of solo, team, role"),
        ("[team]\nmode = 1\n", "must be one of"),
        ('[team]\nagents = "on"\n', "unknown keys: agents"),
        ('team = "solo"\n', "must be a table"),
        ("[team\n", "cannot read devkit.toml"),
    ],
)
def test_a_bad_setting_is_bad_input(tmp_path: Path, text: str, words: str) -> None:
    _write(tmp_path, text)
    with pytest.raises(TaskError, match=words):
        mode.read_mode(tmp_path)


def test_the_command_exits_2_on_a_bad_setting(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path, '[team]\nmode = "all"\n')
    assert _main(tmp_path) == 2
    assert "must be one of" in capsys.readouterr().out
