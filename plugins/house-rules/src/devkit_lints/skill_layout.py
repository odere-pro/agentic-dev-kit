from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from devkit_lints.skill_lint import Plugin

HEADINGS = ("## What it does", "## Commands", "## Code", "## Evals", "## Limits")
FOLDERS = ("references", "examples")
CODE_HEADING = "## Code"
NO_CODE = "No code."
COMMAND_MODULE = re.compile(r"-m (devkit_[a-z0-9_]+(?:\.[a-z0-9_]+)*)")
TABLE_PATH = re.compile(r"`([^`\s]+\.py)`")


def _body(skill_md: Path) -> str:
    parts = skill_md.read_text(encoding="utf-8").split("---", 2)
    return parts[2] if len(parts) == 3 else parts[0]


def _section(readme: str, heading: str) -> str:
    lines = readme.splitlines()
    if heading not in lines:
        return ""
    rest = lines[lines.index(heading) + 1 :]
    end = next((i for i, line in enumerate(rest) if line.startswith("## ")), len(rest))
    return "\n".join(rest[:end])


def _module_file(module: str) -> str:
    parts = module.split(".")
    return f"{parts[0]}/__main__.py" if len(parts) == 1 else "/".join(parts) + ".py"


def _folder_problems(where: str, skill: Path) -> list[str]:
    def has_file(folder: str) -> bool:
        path = skill / folder
        return path.is_dir() and any(p.is_file() for p in path.iterdir())

    return [f"{where}: {folder}/ needs one file or more" for folder in FOLDERS if not has_file(folder)]


def _code_problems(where: str, plugin_root: Path, skill: Path, readme: str) -> list[str]:
    section = _section(readme, CODE_HEADING)
    listed = TABLE_PATH.findall(section)
    if not listed and NO_CODE not in section:
        return [f"{where}: README.md Code section needs a path row or the line '{NO_CODE}'"]
    gone = [
        f"{where}: README.md names {rel}, which does not exist" for rel in listed if not (plugin_root / rel).is_file()
    ]
    wanted = sorted({_module_file(m) for m in COMMAND_MODULE.findall(_body(skill / "SKILL.md"))})
    unlisted = [
        f"{where}: README.md Code table does not list {rel}"
        for rel in wanted
        if not any(path.endswith(rel) for path in listed)
    ]
    return gone + unlisted


def _skill_problems(plugin: Plugin, skill: Path) -> list[str]:
    where = f"{plugin.name}:{skill.name}"
    readme_path = skill / "README.md"
    if not readme_path.is_file():
        return [f"{where}: no README.md in the skill folder", *_folder_problems(where, skill)]
    readme = readme_path.read_text(encoding="utf-8")
    lines = readme.splitlines()
    headings = [f"{where}: README.md has no heading '{h}'" for h in HEADINGS if h not in lines]
    code = _code_problems(where, plugin.root, skill, readme) if CODE_HEADING in lines else []
    return [*headings, *code, *_folder_problems(where, skill)]


def check_layout(plugin: Plugin) -> list[str]:
    skills = sorted(p.parent for p in plugin.skills.glob("*/SKILL.md"))
    return [problem for skill in skills for problem in _skill_problems(plugin, skill)]
