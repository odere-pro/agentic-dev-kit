from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # noqa: UP036
    sys.stderr.write("keep_timestamp: python-too-old: python3 is older than 3.11. Put Python 3.11+ first on PATH.\n")
    sys.exit(1)

import re
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from hook_io import SILENT, HookError, OnFailure, Outcome, deny, project_root, read_event, run

HOOK = "keep_timestamp"
EVENT = "PreToolUse"
ON_FAILURE: OnFailure = "continue"
TOOLS = frozenset({"Edit", "Write", "MultiEdit"})
SUFFIX = ".md"
FENCE = "---"
KEY = "timestamp:"
CONFIG = "devkit.toml"
EXEMPT = ("**/SKILL.md", "**/agents/*.md", "**/commands/*.md", ".github/pull_request_template.md")
REASON = "the front matter timestamp is the creation time; do not change it"


def timestamp(text: str) -> str | None:
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != FENCE:
        return None
    for line in lines[1:]:
        if line.rstrip() == FENCE:
            return None
        if line.startswith(KEY):
            return line[len(KEY) :].strip()
    return None


def glob_regex(pattern: str) -> re.Pattern[str]:
    parts = re.split(r"(\*\*/|/\*\*|\*\*|\*|\?)", pattern)
    table = {"**/": "(?:.*/)?", "/**": "(?:/.*)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    return re.compile("".join(table.get(p, re.escape(p)) for p in parts) + r"\Z")


def exempt_patterns(root: Path | None) -> Sequence[str]:
    path = root / CONFIG if root else None
    if path is None or not path.is_file():
        return EXEMPT
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise HookError("bad-config", f"{CONFIG} cannot be read ({type(error).__name__})", f"Fix {CONFIG}") from error
    table = data.get("frontmatter", {})
    found = table.get("exempt", EXEMPT) if isinstance(table, dict) else EXEMPT
    return tuple(p for p in found if isinstance(p, str)) if isinstance(found, list) else EXEMPT


def is_exempt(path: Path, root: Path | None) -> bool:
    relative = path.as_posix().lstrip("/")
    if root is not None and path.is_relative_to(root):
        relative = path.relative_to(root).as_posix()
    return any(glob_regex(p).match(relative) for p in exempt_patterns(root))


def replaced(text: str, edit: Mapping[str, Any]) -> str | None:
    old, new = edit.get("old_string"), edit.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
        return None
    return text.replace(old, new) if edit.get("replace_all") is True else text.replace(old, new, 1)


def after(tool: str, tool_input: Mapping[str, Any], text: str) -> str | None:
    if tool == "Write":
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    edits = tool_input.get("edits") if tool == "MultiEdit" else [tool_input]
    result: str | None = text
    for edit in edits if isinstance(edits, list) else []:
        result = replaced(result, edit) if result is not None and isinstance(edit, Mapping) else None
    return result


def answer(raw: str, env: Mapping[str, str]) -> Outcome:
    event = read_event(raw)
    tool, raw_path = event.text("tool_name"), event.text("tool_input", "file_path")
    path = Path(raw_path)
    if tool not in TOOLS or path.suffix != SUFFIX or not path.is_absolute() or not path.is_file():
        return SILENT
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return SILENT
    old = timestamp(text)
    if old is None:
        return SILENT
    root = project_root(event.text("cwd"), env)
    if is_exempt(path, root):
        return SILENT
    tool_input = event.get("tool_input")
    new_text = after(tool, tool_input if isinstance(tool_input, Mapping) else {}, text)
    if new_text is None or timestamp(new_text) == old:
        return SILENT
    return deny(REASON)


if __name__ == "__main__":
    sys.exit(run(HOOK, EVENT, answer, ON_FAILURE))
