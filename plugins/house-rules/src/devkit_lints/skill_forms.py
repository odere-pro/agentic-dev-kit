from __future__ import annotations

import fnmatch
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from devkit_lints.skill_lint import Plugin

COMMAND = re.compile(r"python3? -m (devkit_\w+(?:\.\w+)*)|uv run (devkit-\w+)")
PLUGIN_FORM = "PYTHONPATH=${CLAUDE_PLUGIN_ROOT}/src python3 -m"
BASH_ENTRY = re.compile(r"\bBash(?:\(([^)]*)\))?")
ALLOWED_LINE = re.compile(r"^allowed-tools:(.*)$", re.M)


def _packages(plugin: Plugin) -> set[str]:
    src = plugin.root / "src"
    if not src.is_dir():
        return set()
    return {p.name for p in src.iterdir() if p.is_dir() and any(p.glob("*.py"))}


def named_modules(text: str) -> list[str]:
    return sorted({m.group(1) or m.group(2).replace("-", "_") for m in COMMAND.finditer(text)})


def _patterns(allowed: str) -> list[str]:
    return [m.group(1) if m.group(1) is not None else "*" for m in BASH_ENTRY.finditer(allowed)]


def _permitted(module: str, patterns: list[str]) -> bool:
    sample = f"PYTHONPATH=/plugin/src python3 -m {module}"
    return any(fnmatch.fnmatchcase(sample, pattern) for pattern in patterns)


def _foreign(module: str, plugin: Plugin, every: list[Plugin], text: str) -> list[str]:
    package = module.split(".")[0]
    owners = [p.name for p in every if p.root != plugin.root and package in _packages(p)]
    if not owners:
        return [f"{module} is in no plugin"]
    if any(f"if the plugin `{owner}` is installed" in text.lower() for owner in owners):
        return []
    return [f"{module} needs the sentence 'if the plugin `{owners[0]}` is installed'"]


def _own(modules: list[str], text: str, allowed: str) -> list[str]:
    if not modules:
        return []
    if PLUGIN_FORM not in text:
        return [f"names {modules[0]} but not the plugin form `{PLUGIN_FORM}`"]
    patterns = _patterns(allowed)
    return [f"allowed-tools does not permit the plugin form for {m}" for m in modules if not _permitted(m, patterns)]


def check_skill(plugin: Plugin, every: list[Plugin], skill_md: Path) -> list[str]:
    text = skill_md.read_text(encoding="utf-8")
    match = ALLOWED_LINE.search(text)
    allowed = match.group(1) if match else ""
    own_packages = _packages(plugin)
    modules = named_modules(text)
    own = [m for m in modules if m.split(".")[0] in own_packages]
    other = [m for m in modules if m.split(".")[0] not in own_packages]
    found = _own(own, text, allowed)
    for module in other:
        found += _foreign(module, plugin, every, text)
    return [f"{plugin.name}:{skill_md.parent.name}: {p}" for p in found]


def check_forms(plugin: Plugin, every: list[Plugin]) -> list[str]:
    return [p for md in sorted(plugin.skills.glob("*/SKILL.md")) for p in check_skill(plugin, every, md)]
