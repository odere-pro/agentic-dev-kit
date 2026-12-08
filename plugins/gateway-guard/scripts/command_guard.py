"""PreToolUse (Bash): block shell commands that bypass the model gateway or set a provider key.

Reads `allowed_hosts` and `models` from `devkit.toml` [regcheck]. The hosts of every model route
also pass. The message holds kinds only, never the command, a host or a key value. Fails closed on
an error, but never twice in a row, so Claude is never stuck.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from hooklib import (
    bare_host_off_allowlist,
    block,
    error_marker,
    fail_closed_once,
    load_config,
    off_allowlist,
    permitted_hosts,
    project_root,
    read_event,
)

STATE_ENV = "COMMAND_GUARD_STATE_DIR"
STATE_NAME = "command_guard.error"
KEY_NAME = r"[A-Z][A-Z0-9_]*(?:API_KEY|SECRET_KEY|AUTH_TOKEN)"
PYTHON_CALL = re.compile(r"\bpython[\d.]*\b|\.py\b|\buv\s+run\b|\bnode\b")
KEY_ASSIGNMENT = re.compile(rf"\b{KEY_NAME}[\"'\]]*\s*=(?!=)|\b(?:putenv|setdefault)\(\s*[\"']{KEY_NAME}\b")


def problem_kinds(command: str, hosts: frozenset[str]) -> list[str]:
    kinds = []
    if off_allowlist(command, hosts) or bare_host_off_allowlist(command, hosts):
        kinds.append("host-off-allowlist")
    if PYTHON_CALL.search(command) and KEY_ASSIGNMENT.search(command):
        kinds.append("provider-key-set")
    return kinds


def decide(event: dict[str, Any], hosts: frozenset[str]) -> str:
    if event.get("tool_name") != "Bash":
        return ""
    kinds = problem_kinds(str((event.get("tool_input") or {}).get("command", "")), hosts)
    if not kinds:
        return ""
    return block(
        f"One model door. Blocked kinds: {', '.join(kinds)}. "
        "Model calls go through the gateway; hosts come from `allowed_hosts` and the routes named in devkit.toml. "
        "Keys reach code only through the environment the owner sets."
    )


def _marker() -> Path:
    return error_marker(STATE_ENV, STATE_NAME)


def main() -> int:
    root = project_root()
    try:
        hosts = permitted_hosts(load_config(root), root)
        out = decide(read_event(), hosts)
        _marker().unlink(missing_ok=True)
    except Exception as exc:  # noqa: BLE001
        out = fail_closed_once(_marker(), "command_guard", exc, "Retry the command once.")
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
