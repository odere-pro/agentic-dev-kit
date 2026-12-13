from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import resolve_root, skip_set

pytestmark = pytest.mark.req("SO-07")


def test_resolve_root_takes_the_given_folder_or_the_session_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert resolve_root(tmp_path / "x" / "..") == tmp_path.resolve()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    assert resolve_root(None) == tmp_path.resolve()


def test_skip_set_adds_the_lints_skip_list(tmp_path: Path) -> None:
    assert skip_set(tmp_path, {"a"}) == {"a"}
    (tmp_path / "devkit.toml").write_text('[lints]\nskip = ["b"]\n')
    assert skip_set(tmp_path, {"a"}) == {"a", "b"}
