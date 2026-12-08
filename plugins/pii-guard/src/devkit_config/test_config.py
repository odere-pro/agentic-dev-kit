"""The config loader reads devkit.toml from the project root."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_config import apps, load, project_root, table

pytestmark = pytest.mark.req("CFG-01")


def test_devkit_toml_gives_apps_and_tables(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["a"]\n[lints]\nskip = ["x"]\n')
    assert apps(tmp_path) == ["a"]
    assert table(tmp_path, "lints") == {"skip": ["x"]}


def test_other_file_names_are_not_read(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[project]\napps = ["a"]\n')
    assert load(tmp_path) == {}


def test_no_file_gives_empty_config(tmp_path: Path) -> None:
    assert load(tmp_path) == {}


def test_project_root_finds_the_nearest_folder_with_devkit_toml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    (tmp_path / "devkit.toml").write_text("")
    deep = tmp_path / "a/b"
    deep.mkdir(parents=True)
    assert project_root(deep) == tmp_path.resolve()
