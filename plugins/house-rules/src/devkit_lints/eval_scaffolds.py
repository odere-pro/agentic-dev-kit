from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from devkit_lints.skill_lint import Plugin

LAUNCHER = "''''exec python3 -I \"$0\" \"$@\" # '''"
SCRIPT_KEY = re.compile(r"^\s+scaffold_script:\s*(\S+)\s*$", re.M)
SKIP = {".venv", "node_modules", ".git"}


def shell_files(root: Path, plugin: Plugin) -> list[str]:
    found = (p for p in sorted(plugin.root.rglob("*.sh")) if not SKIP & set(p.relative_to(plugin.root).parts))
    return [f"{p.relative_to(root).as_posix()}: a shell file; write it in Python" for p in found]


def _script_problem(case: Path, name: str) -> str | None:
    script = (case / name).resolve()
    if not script.is_relative_to(case.resolve()):
        return f"scaffold_script {name} is outside the case folder"
    if script.suffix != ".py":
        return f"scaffold_script {name} is not a .py file"
    if not script.is_file():
        return f"scaffold_script {name} does not exist"
    lines = script.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != LAUNCHER:
        return f"{name} line 1 is not the launcher line"
    return None


def case_problems(plugin: Plugin) -> list[str]:
    problems = []
    for case_yaml in sorted(plugin.evals.glob("*/case.yaml")):
        found = SCRIPT_KEY.search(case_yaml.read_text(encoding="utf-8"))
        problem = _script_problem(case_yaml.parent, found.group(1).strip("'\"")) if found else None
        if problem:
            problems.append(f"{plugin.name}:{case_yaml.parent.name}: {problem}")
    return problems


def check(root: Path, plugins: list[Plugin]) -> list[str]:
    return [p for pl in plugins for p in shell_files(root, pl) + case_problems(pl)]
