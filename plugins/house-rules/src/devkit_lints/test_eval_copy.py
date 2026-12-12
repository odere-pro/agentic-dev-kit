"""The eval copy is a plugin copy without dependencies, so that `claude plugin eval` loads it alone."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_lints import eval_copy

pytestmark = pytest.mark.req("HR-16")


def _plugin(root: Path) -> Path:
    plugin = root / "demo"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / "skills" / "one").mkdir(parents=True)
    (plugin / "skills" / "one" / "SKILL.md").write_text("one\n", encoding="utf-8")
    manifest = {"name": "demo", "version": "1.0.0", "dependencies": ["other"]}
    (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    return plugin


def _manifest(plugin: Path) -> dict[str, object]:
    return dict(json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")))


def test_copy_drops_dependencies_and_keeps_the_rest(tmp_path: Path) -> None:
    src = _plugin(tmp_path / "src")
    dest = tmp_path / "out" / "demo"

    eval_copy.copy(src, dest)

    assert _manifest(dest) == {"name": "demo", "version": "1.0.0"}
    assert (dest / "skills" / "one" / "SKILL.md").read_text(encoding="utf-8") == "one\n"


def test_copy_leaves_the_source_manifest_unchanged(tmp_path: Path) -> None:
    src = _plugin(tmp_path / "src")

    eval_copy.copy(src, tmp_path / "out" / "demo")

    assert _manifest(src)["dependencies"] == ["other"]


def test_copy_replaces_an_old_copy(tmp_path: Path) -> None:
    src = _plugin(tmp_path / "src")
    dest = tmp_path / "out" / "demo"
    (dest / "stale").mkdir(parents=True)

    eval_copy.copy(src, dest)

    assert not (dest / "stale").exists()


def test_main_prints_the_copy_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = _plugin(tmp_path / "src")
    dest = tmp_path / "out" / "demo"

    code = eval_copy.main([str(src), str(dest)])

    assert code == 0
    assert capsys.readouterr().out.strip() == str(dest)


def test_main_exits_2_without_a_manifest(tmp_path: Path) -> None:
    code = eval_copy.main([str(tmp_path), str(tmp_path / "out")])

    assert code == eval_copy.USAGE_ERROR
