"""Spec of the [hooks] table: defaults, flags, exclude patterns and the errors that name a key."""

from __future__ import annotations

from pathlib import Path

import hook_settings
import pytest

from hook_io import HookError

pytestmark = pytest.mark.req("HR-HOOK-FIX")


def _load(tmp_path: Path, text: str | None) -> hook_settings.HookSettings:
    if text is not None:
        (tmp_path / "devkit.toml").write_text(text, encoding="utf-8")
    return hook_settings.load(tmp_path)


@pytest.mark.parametrize("text", [None, "", "[lints]\nskip = []\n", "[hooks]\n"])
def test_both_hooks_are_off_without_a_hooks_table(tmp_path: Path, text: str | None) -> None:
    assert _load(tmp_path, text) == hook_settings.HookSettings()


def test_flags_and_patterns_are_read(tmp_path: Path) -> None:
    found = _load(tmp_path, '[hooks]\npython_fix = true\nstop_check = true\nfix_exclude = ["gen/*", "*_pb2.py"]\n')
    assert (found.python_fix, found.stop_check) == (True, True)
    assert found.excluded("gen/deep/a.py") and found.excluded("api_pb2.py") and not found.excluded("src/a.py")


@pytest.mark.parametrize(
    ("text", "detail"),
    [
        ("[hooks\n", "devkit.toml cannot be read (TOMLDecodeError)"),
        ('hooks = "on"\n', "devkit.toml [hooks] is not a table"),
        ('[hooks]\npython_fix = "yes"\n', "devkit.toml [hooks] key python_fix is not true or false"),
        ('[hooks]\nfix_exclude = "gen/*"\n', "devkit.toml [hooks] key fix_exclude is not a list of strings"),
        ("[hooks]\nruff = true\n", "devkit.toml [hooks] has an unknown key ruff"),
    ],
)
def test_a_wrong_table_names_the_key_and_never_the_value(tmp_path: Path, text: str, detail: str) -> None:
    with pytest.raises(HookError) as caught:
        _load(tmp_path, text)
    assert (caught.value.code, caught.value.detail, caught.value.fix) == ("bad-config", detail, "Fix devkit.toml")


def test_ruff_reads_no_settings_above_a_project_without_its_own(tmp_path: Path) -> None:
    assert hook_settings.ruff_config(tmp_path) == ("--isolated",)
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    assert hook_settings.ruff_config(tmp_path) == ()
