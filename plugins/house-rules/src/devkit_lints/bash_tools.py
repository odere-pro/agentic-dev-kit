from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from devkit_lints.skill_lint import frontmatter

TOOL_KEYS = ("allowed-tools", "tools")
BARE = "Bash"
GUARD_NAME = "RESTRICTED_AGENTS"
HOOK_SCRIPT = re.compile(r"scripts/([A-Za-z0-9_]+)\.py")
SKILL_TEXT = "bare Bash in allowed-tools: name each Bash(...) form"
AGENT_TEXT = f"bare Bash, and no PreToolUse Bash hook in scripts/ lists this agent in {GUARD_NAME}"


def _split(text: str) -> list[str]:
    items, depth, start = [], 0, 0
    for index, char in enumerate(text):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == "," and depth == 0:
            items.append(text[start:index])
            start = index + 1
    items.append(text[start:])
    return [item.strip() for item in items if item.strip()]


def _data(path: Path) -> dict[str, object]:
    try:
        return frontmatter(path)
    except (ValueError, OSError):
        return {}


def tool_items(data: dict[str, object]) -> list[str]:
    items: list[str] = []
    for key in TOOL_KEYS:
        value = data.get(key)
        if isinstance(value, list):
            items += [str(item).strip() for item in value]
        elif isinstance(value, str):
            items += _split(value)
    return items


def tool_text(path: Path) -> str:
    return " ".join(tool_items(_data(path)))


def _names(script: Path) -> frozenset[str]:
    try:
        tree = ast.parse(script.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, SyntaxError):
        return frozenset()
    for node in tree.body:
        if not isinstance(node, ast.Assign) or GUARD_NAME not in [
            t.id for t in node.targets if isinstance(t, ast.Name)
        ]:
            continue
        call = node.value
        found = call.args[0] if isinstance(call, ast.Call) and call.args else None
        if isinstance(found, ast.Set):
            return frozenset(e.value for e in found.elts if isinstance(e, ast.Constant) and isinstance(e.value, str))
    return frozenset()


def _runs_before_bash(matcher: object) -> bool:
    if not isinstance(matcher, str) or matcher in ("", "*"):
        return matcher in ("", "*")
    try:
        return re.fullmatch(matcher, BARE) is not None
    except re.error:
        return False


def _hook_commands(plugin_root: Path) -> list[str]:
    try:
        data = json.loads((plugin_root / "hooks/hooks.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    entries = data.get("hooks", {}).get("PreToolUse", []) if isinstance(data, dict) else []
    return [
        str(hook.get("command", ""))
        for entry in entries
        if isinstance(entry, dict) and _runs_before_bash(entry.get("matcher", ""))
        for hook in entry.get("hooks", [])
        if isinstance(hook, dict)
    ]


def guarded_agents(plugin_root: Path) -> frozenset[str]:
    scripts = [HOOK_SCRIPT.search(command) for command in _hook_commands(plugin_root)]
    names: frozenset[str] = frozenset()
    for found in scripts:
        if found:
            names |= _names(plugin_root / "scripts" / f"{found.group(1)}.py")
    return names


def bare_problem(path: Path) -> str | None:
    data = _data(path)
    if BARE not in tool_items(data):
        return None
    if path.name == "SKILL.md":
        return SKILL_TEXT
    name = str(data.get("name") or path.stem)
    return None if name in guarded_agents(path.parents[1]) else AGENT_TEXT
