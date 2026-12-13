from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import skill_forms
from devkit_lints.skill_lint import load_plugin

pytestmark = pytest.mark.req("R5-C1")

FORM = "PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m devkit_demo.tool"
ALLOW = "Read, Bash(uv run python -m devkit_demo*), Bash(PYTHONPATH=* python3 -m devkit_demo*)"


def _skill(root: Path, plugin: str, name: str, allowed: str, body: str, pkg: str = "devkit_demo") -> None:
    base = root / plugin
    (base / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (base / ".claude-plugin/plugin.json").write_text(f'{{"name": "{plugin}"}}', encoding="utf-8")
    (base / "src" / pkg).mkdir(parents=True, exist_ok=True)
    (base / "src" / pkg / "tool.py").write_text("X = 1\n", encoding="utf-8")
    folder = base / "skills" / name
    folder.mkdir(parents=True, exist_ok=True)
    text = f'---\nname: {name}\ndescription: "Use when asked."\nallowed-tools: {allowed}\n---\n\n{body}\n'
    (folder / "SKILL.md").write_text(text, encoding="utf-8")


def _check(root: Path, plugin: str) -> list[str]:
    every = [load_plugin(p) for p in sorted(root.iterdir())]
    own = next(p for p in every if p.root.name == plugin)
    return skill_forms.check_forms(own, every)


def test_a_skill_with_the_plugin_form_and_the_entry_passes(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", ALLOW, f"Run `uv run python -m devkit_demo.tool`. Else run `{FORM}`.")
    assert _check(tmp_path, "demo") == []


def test_a_skill_without_the_plugin_form_fails_and_names_the_skill(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", ALLOW, "Run `uv run python -m devkit_demo.tool`.")
    problems = _check(tmp_path, "demo")
    assert len(problems) == 1
    assert problems[0].startswith("demo:s:")


def test_a_skill_whose_allowed_tools_miss_the_form_fails(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", "Read, Bash(uv run python -m devkit_demo*)", f"Run `{FORM}`.")
    assert any("allowed-tools" in p for p in _check(tmp_path, "demo"))


def test_a_bare_bash_entry_allows_the_form(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", "Read, Bash", f"Run `{FORM}`.")
    assert _check(tmp_path, "demo") == []


def test_a_console_script_counts_as_a_command_of_its_package(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", ALLOW, "Run `uv run devkit-demo status`.")
    assert len(_check(tmp_path, "demo")) == 1


def test_a_skill_with_no_command_passes(tmp_path: Path) -> None:
    _skill(tmp_path, "demo", "s", "Read", "Read the file.")
    assert _check(tmp_path, "demo") == []


def test_a_command_of_another_plugin_needs_the_installed_sentence(tmp_path: Path) -> None:
    _skill(tmp_path, "other", "o", "Read", "Read the file.", pkg="devkit_other")
    _skill(tmp_path, "demo", "s", "Read, Bash", "Run `python -m devkit_other.tool`.")
    assert len(_check(tmp_path, "demo")) == 1


def test_a_command_of_another_plugin_passes_with_the_installed_sentence(tmp_path: Path) -> None:
    _skill(tmp_path, "other", "o", "Read", "Read the file.", pkg="devkit_other")
    body = "If the plugin `other` is installed, run `python -m devkit_other.tool`."
    _skill(tmp_path, "demo", "s", "Read, Bash", body)
    assert _check(tmp_path, "demo") == []


def test_a_command_of_a_package_that_no_plugin_holds_fails(tmp_path: Path) -> None:
    _skill(
        tmp_path, "demo", "s", "Read, Bash", "If the plugin `ghost` is installed, run `python -m devkit_ghost.tool`."
    )
    assert len(_check(tmp_path, "demo")) == 1
