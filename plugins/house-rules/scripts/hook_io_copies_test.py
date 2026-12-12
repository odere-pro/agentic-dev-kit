"""Every plugin that uses the shared hook edge keeps a byte-equal copy of the house-rules source."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.req("HR-HOOK-IO")

SOURCE = Path(__file__).resolve().parent / "hook_io.py"
PLUGINS = SOURCE.parents[2]


def copies(plugins: Path) -> list[Path]:
    return sorted(p for p in plugins.glob("*/scripts/hook_io.py") if p.resolve() != SOURCE)


def drifted(plugins: Path) -> list[str]:
    text = SOURCE.read_bytes()
    return [str(p.relative_to(plugins)) for p in copies(plugins) if p.read_bytes() != text]


def test_every_copy_of_hook_io_equals_the_source() -> None:
    assert drifted(PLUGINS) == []


def test_a_changed_copy_is_reported_by_its_plugin_path(tmp_path: Path) -> None:
    for name, text in (("a", SOURCE.read_bytes()), ("b", b"changed")):
        (tmp_path / name / "scripts").mkdir(parents=True)
        (tmp_path / name / "scripts/hook_io.py").write_bytes(text)
    assert drifted(tmp_path) == ["b/scripts/hook_io.py"]
