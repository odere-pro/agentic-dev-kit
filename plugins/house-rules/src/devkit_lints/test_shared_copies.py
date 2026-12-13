from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import shared_copies as sc

pytestmark = pytest.mark.req("R5-M1")


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _kit(root: Path) -> None:
    _write(root, "plugins/pii-guard/src/devkit_config/a.py", "A = 1\n")
    _write(root, "plugins/pii-guard/src/devkit_config/sub/b.txt", "b\n")
    _write(root, "plugins/pii-guard/src/devkit_privacy/p.py", "P = 1\n")
    _write(root, "plugins/other/src/devkit_config/a.py", "A = 1\n")
    _write(root, "plugins/other/src/devkit_config/sub/b.txt", "b\n")
    _write(root, "plugins/other/src/devkit_x/m.py", "import devkit_config\n")


def _codes(root: Path) -> list[str]:
    return [f.code for f in sc.scan(root)]


def test_equal_copies_pass(tmp_path: Path) -> None:
    _kit(tmp_path)
    assert sc.scan(tmp_path) == []


def test_a_changed_file_is_found(tmp_path: Path) -> None:
    _kit(tmp_path)
    _write(tmp_path, "plugins/other/src/devkit_config/a.py", "A = 2\n")
    assert _codes(tmp_path) == ["SC-02"]


def test_a_missing_file_and_an_extra_file_are_found(tmp_path: Path) -> None:
    _kit(tmp_path)
    (tmp_path / "plugins/other/src/devkit_config/sub/b.txt").unlink()
    _write(tmp_path, "plugins/other/src/devkit_config/extra.py", "")
    assert sorted(_codes(tmp_path)) == ["SC-01", "SC-03"]


def test_a_plugin_that_imports_a_shared_package_needs_a_copy(tmp_path: Path) -> None:
    _kit(tmp_path)
    _write(tmp_path, "plugins/third/src/devkit_y/m.py", "from devkit_privacy.p import P\n")
    found = sc.scan(tmp_path)
    assert [(f.code, f.rel) for f in found] == [("SC-04", "plugins/third/src/devkit_y/m.py")]


def test_pycache_is_not_part_of_a_copy(tmp_path: Path) -> None:
    _kit(tmp_path)
    _write(tmp_path, "plugins/other/src/devkit_config/__pycache__/a.pyc", "x")
    assert sc.scan(tmp_path) == []


def test_main_prints_the_count_and_exits_1_on_drift(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _kit(tmp_path)
    assert sc.main(["--root", str(tmp_path)]) == 0
    _write(tmp_path, "plugins/other/src/devkit_config/a.py", "A = 2\n")
    assert sc.main(["--root", str(tmp_path)]) == 1
    assert "lint-shared: 1 problems" in capsys.readouterr().out
