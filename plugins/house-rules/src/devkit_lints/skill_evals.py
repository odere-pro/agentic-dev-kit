from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from devkit_lints.settings import ConfigError, typed_table

if TYPE_CHECKING:
    from devkit_lints.skill_lint import Plugin

TAGS = re.compile(r"^tags:\s*\[([^\]]*)\]", re.M)
GRADER_START = re.compile(r"^\s*- name:", re.M)
FORBIDS = re.compile(r"^\s*max:\s*0\s*$", re.M)
TRIGGER = "trigger"
SKILLS_DEFAULTS: dict[str, list[str]] = {"trigger_only": []}


@dataclass(frozen=True)
class Case:
    name: str
    tags: tuple[str, ...]
    graders: tuple[str, ...]


def tags(text: str) -> tuple[str, ...]:
    found = TAGS.search(text)
    if not found:
        return ()
    return tuple(t.strip().strip("'\"") for t in found.group(1).split(",") if t.strip())


def _case(folder: Path) -> Case | None:
    yaml_file, prompt = folder / "case.yaml", folder / "prompt.md"
    files = sorted((folder / "graders").glob("*.md"))
    graders = tuple(g.read_text(encoding="utf-8") for g in files)
    if yaml_file.is_file():
        text = yaml_file.read_text(encoding="utf-8")
        return Case(folder.name, tags(text), (*GRADER_START.split(text)[1:], *graders))
    if prompt.is_file():
        return Case(folder.name, tags(prompt.read_text(encoding="utf-8")), graders)
    return None


def cases(plugin: Plugin) -> list[Case]:
    found = (_case(folder) for folder in sorted(plugin.evals.glob("*")) if folder.is_dir())
    return [c for c in found if c is not None]


def _requires(name: str, grader: str) -> bool:
    loads = re.compile(rf"skill.*(?<![\w-]){re.escape(name)}[\"')]")
    return any(loads.search(line) for line in grader.splitlines()) and not FORBIDS.search(grader)


def _plugin_problems(plugin: Plugin, exempt: set[str]) -> list[str]:
    behaviour = [c for c in cases(plugin) if TRIGGER not in c.tags]
    names = sorted(p.parent.name for p in plugin.skills.glob("*/SKILL.md"))
    return [
        f"{plugin.name}:{name}: no behaviour eval case (a case that names the skill and has no trigger tag)"
        for name in names
        if name not in exempt and not any(_requires(name, g) for c in behaviour for g in c.graders)
    ]


def check(root: Path, plugins: list[Plugin]) -> list[str]:
    try:
        exempt = set(typed_table(root, "skills", SKILLS_DEFAULTS)["trigger_only"])
    except ConfigError as exc:
        return [str(exc)]
    return [p for plugin in plugins for p in _plugin_problems(plugin, exempt)]
