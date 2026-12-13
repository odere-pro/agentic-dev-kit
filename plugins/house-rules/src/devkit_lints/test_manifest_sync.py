from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_lints import manifest_sync

pytestmark = pytest.mark.req("R5-C2")


def _write(root: Path, market: dict[str, str], plugin: dict[str, str] | None) -> None:
    (root / ".claude-plugin").mkdir(parents=True)
    entry = {"name": "demo", "source": "./plugins/demo", **market}
    (root / ".claude-plugin/marketplace.json").write_text(json.dumps({"plugins": [entry]}), encoding="utf-8")
    if plugin is not None:
        folder = root / "plugins/demo/.claude-plugin"
        folder.mkdir(parents=True)
        (folder / "plugin.json").write_text(json.dumps({"name": "demo", **plugin}), encoding="utf-8")


def test_equal_version_and_description_pass(tmp_path: Path) -> None:
    both = {"version": "1.0.0", "description": "Same."}
    _write(tmp_path, both, both)
    assert manifest_sync.check_manifests(tmp_path) == []


def test_a_different_description_names_the_plugin_and_the_field(tmp_path: Path) -> None:
    _write(tmp_path, {"version": "1.0.0", "description": "A."}, {"version": "1.0.0", "description": "B."})
    assert manifest_sync.check_manifests(tmp_path) == [
        "demo: description differs between marketplace.json and plugin.json"
    ]


def test_a_different_version_names_the_field(tmp_path: Path) -> None:
    _write(tmp_path, {"version": "1.0.0", "description": "A."}, {"version": "1.1.0", "description": "A."})
    assert manifest_sync.check_manifests(tmp_path) == ["demo: version differs between marketplace.json and plugin.json"]


def test_a_missing_plugin_manifest_is_a_problem(tmp_path: Path) -> None:
    _write(tmp_path, {"version": "1.0.0", "description": "A."}, None)
    assert len(manifest_sync.check_manifests(tmp_path)) == 1


def test_a_repo_without_a_marketplace_has_no_problem(tmp_path: Path) -> None:
    assert manifest_sync.check_manifests(tmp_path) == []
