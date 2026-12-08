"""PreToolUse (Write, Edit, MultiEdit): block an agent edit of `approved_by` or `approved_on`.

A person approves the intent in the acceptance file; no agent does. The hook compares the approval
values of each requirement before and after the edit. Other fields pass. The message holds kinds
only, never a value. Fails closed on an internal error, but never twice in a row.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from hooklib import block, error_marker, fail_closed_once, project_root, read_event, worklog_setting

STATE_ENV = "APPROVAL_GUARD_STATE_DIR"
STATE_NAME = "approval_guard.error"
DEFAULT_PATTERN = "{app}/spec/acceptance.yaml"
EDIT_TOOLS = {"Write", "Edit", "MultiEdit"}
ID_LINE = re.compile(r"^\s*-?\s*id:\s*(\S+)")
APPROVAL_LINE = re.compile(r"^\s*(approved_by|approved_on)\s*:\s*(.*?)\s*$")
EMPTY = ("", "")


def _clean(value: str) -> str:
    return value.strip().strip("\"'").strip()


def approvals(text: str) -> dict[str, tuple[str, str]]:
    """Map each requirement ID to its (approved_by, approved_on) values."""
    found: dict[str, dict[str, str]] = {}
    current = ""
    for line in text.splitlines():
        id_match = ID_LINE.match(line)
        if id_match:
            current = id_match.group(1)
            found.setdefault(current, {})
            continue
        approval = APPROVAL_LINE.match(line)
        if approval and current:
            found[current][approval.group(1)] = _clean(approval.group(2))
    return {rid: (v.get("approved_by", ""), v.get("approved_on", "")) for rid, v in found.items()}


def approvals_changed(before: str, after: str) -> bool:
    old, new = approvals(before), approvals(after)
    if any(new[rid] != old.get(rid, EMPTY) for rid in new):
        return True
    return any(values != EMPTY and rid not in new for rid, values in old.items())


def _apply(text: str, old: str, new: str, replace_all: bool) -> str:
    return text.replace(old, new) if replace_all else text.replace(old, new, 1)


def result_text(tool: str, tool_input: dict[str, Any], current: str) -> str:
    if tool == "Write":
        return str(tool_input.get("content", ""))
    edits = tool_input.get("edits") if tool == "MultiEdit" else [tool_input]
    text = current
    for edit in edits or []:
        old, new = str(edit.get("old_string", "")), str(edit.get("new_string", ""))
        text = _apply(text, old, new, bool(edit.get("replace_all")))
    return text


def _current_text(path: Path) -> str:
    return path.read_text() if path.is_file() else ""


def guarded(root: Path, raw: str) -> Path | None:
    target = Path(raw) if Path(raw).is_absolute() else root / raw
    try:
        relative = target.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None
    pattern = re.escape(worklog_setting(root, "acceptance", DEFAULT_PATTERN)).replace(r"\{app\}", "[^/]+")
    return target if re.fullmatch(pattern, relative) else None


def decide(event: dict[str, Any], root: Path) -> str:
    tool = event.get("tool_name")
    tool_input = event.get("tool_input") or {}
    target = guarded(root, str(tool_input.get("file_path", ""))) if tool in EDIT_TOOLS else None
    if target is None:
        return ""
    current = _current_text(target)
    if not approvals_changed(current, result_text(str(tool), tool_input, current)):
        return ""
    return block(
        "Blocked kind: approval-edit. A person sets `approved_by` and `approved_on` "
        "in the acceptance file. Edit other fields only, and ask the owner to approve."
    )


def _marker() -> Path:
    return error_marker(STATE_ENV, STATE_NAME)


def main() -> int:
    try:
        out = decide(read_event(), project_root())
        _marker().unlink(missing_ok=True)
    except Exception as exc:  # noqa: BLE001 - fail closed once
        out = fail_closed_once(_marker(), "approval_guard", exc, "Retry the edit once.")
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
