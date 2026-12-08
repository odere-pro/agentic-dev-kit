"""The config loader reads devkit.toml first and falls back to the legacy regkit.toml."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_config import apps, load, project_root, table

pytestmark = pytest.mark.req("CFG-FALLBACK")


def test_legacy_regkit_toml_is_read_when_devkit_toml_is_missing(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["old"]\n[lints]\nskip = ["x"]\n')
    assert apps(tmp_path) == ["old"]
    assert table(tmp_path, "lints") == {"skip": ["x"]}


def test_devkit_toml_wins_when_both_files_exist(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["old"]\n')
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["new"]\n')
    assert apps(tmp_path) == ["new"]


def test_no_file_gives_empty_config(tmp_path: Path) -> None:
    assert load(tmp_path) == {}


def test_project_root_finds_a_folder_with_only_the_legacy_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    (tmp_path / "regkit.toml").write_text("")
    deep = tmp_path / "a/b"
    deep.mkdir(parents=True)
    assert project_root(deep) == tmp_path.resolve()
