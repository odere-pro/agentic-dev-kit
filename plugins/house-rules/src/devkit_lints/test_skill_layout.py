from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import skill_layout, skill_lint

pytestmark = pytest.mark.req("HR-30")

SKILL = '---\nname: s\ndescription: "Do s. Use when asked."\n---\n\nRun `python3 -m devkit_demo.tool <file>`.\n'
README = """# s

## What it does

It does s.

## Commands

`python3 -m devkit_demo.tool <file>`

## Code

| Module | Test |
|---|---|
| `src/devkit_demo/tool.py` | `src/devkit_demo/test_tool.py` |

## Evals

`s-trigger`

## Limits

None.
"""


@pytest.fixture
def plugin(tmp_path: Path) -> Path:
    files = {
        ".claude-plugin/plugin.json": '{"name": "p"}',
        "skills/s/SKILL.md": SKILL,
        "skills/s/README.md": README,
        "skills/s/references/rules.md": "# Rules\n",
        "skills/s/examples/basic.md": "# Basic\n",
        "src/devkit_demo/tool.py": "",
        "src/devkit_demo/test_tool.py": "",
    }
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def _problems(plugin: Path) -> list[str]:
    return skill_layout.check_layout(skill_lint.load_plugin(plugin))


def test_complete_skill_folder_has_no_problem(plugin: Path) -> None:
    assert _problems(plugin) == []


def test_missing_readme_is_found(plugin: Path) -> None:
    (plugin / "skills/s/README.md").unlink()
    assert _problems(plugin) == ["p:s: no README.md in the skill folder"]


@pytest.mark.parametrize("folder", ["references", "examples"])
def test_empty_or_missing_folder_is_found(plugin: Path, folder: str) -> None:
    for path in (plugin / "skills/s" / folder).iterdir():
        path.unlink()
    assert _problems(plugin) == [f"p:s: {folder}/ needs one file or more"]
    (plugin / "skills/s" / folder).rmdir()
    assert _problems(plugin) == [f"p:s: {folder}/ needs one file or more"]


def test_missing_heading_is_found(plugin: Path) -> None:
    readme = plugin / "skills/s/README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("## Limits", "## Other"), encoding="utf-8")
    assert _problems(plugin) == ["p:s: README.md has no heading '## Limits'"]


def test_code_table_path_that_does_not_exist_is_found(plugin: Path) -> None:
    (plugin / "src/devkit_demo/test_tool.py").unlink()
    assert _problems(plugin) == ["p:s: README.md names src/devkit_demo/test_tool.py, which does not exist"]


def test_module_in_a_skill_command_must_be_in_the_code_table(plugin: Path) -> None:
    skill = plugin / "skills/s/SKILL.md"
    skill.write_text(SKILL + "Then run `python3 -m devkit_demo.other`.\n", encoding="utf-8")
    assert _problems(plugin) == ["p:s: README.md Code table does not list devkit_demo/other.py"]


def test_package_command_needs_its_main_module_in_the_table(plugin: Path) -> None:
    skill = plugin / "skills/s/SKILL.md"
    skill.write_text(SKILL.replace("devkit_demo.tool", "devkit_demo"), encoding="utf-8")
    assert _problems(plugin) == ["p:s: README.md Code table does not list devkit_demo/__main__.py"]


def test_module_in_the_frontmatter_only_is_not_a_command(plugin: Path) -> None:
    skill = plugin / "skills/s/SKILL.md"
    front = SKILL.replace("---\n\n", "allowed-tools: Bash(python3 -m devkit_demo.gone*)\n---\n\n")
    skill.write_text(front, encoding="utf-8")
    assert _problems(plugin) == []


def test_skill_without_code_states_no_code(plugin: Path) -> None:
    (plugin / "skills/s/SKILL.md").write_text(SKILL.split("\n\n")[0] + "\n\nThink.\n", encoding="utf-8")
    readme = plugin / "skills/s/README.md"
    table = "| Module | Test |\n|---|---|\n| `src/devkit_demo/tool.py` | `src/devkit_demo/test_tool.py` |"
    readme.write_text(readme.read_text(encoding="utf-8").replace(table, "No code."), encoding="utf-8")
    assert _problems(plugin) == []


def test_empty_code_section_is_found(plugin: Path) -> None:
    readme = plugin / "skills/s/README.md"
    table = "| `src/devkit_demo/tool.py` | `src/devkit_demo/test_tool.py` |"
    readme.write_text(readme.read_text(encoding="utf-8").replace(table, ""), encoding="utf-8")
    found = _problems(plugin)
    assert "p:s: README.md Code section needs a path row or the line 'No code.'" in found
