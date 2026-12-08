"""PreToolUse (Write, Edit, MultiEdit): block code that bypasses the model gateway (one model door).

Reads `allowed_hosts`, `gateway_factory` and `models` from `devkit.toml` [regcheck] and the import
keys from [imports]. Scans only the new text of a Python file outside tests. The message holds kinds
and paths, never the text it matched. Fails closed on an error, but never twice in a row.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from import_rules import ImportRules, load_http_exempt_paths, load_import_rules

from hooklib import (
    block,
    error_marker,
    fail_closed_once,
    load_config,
    off_allowlist,
    permitted_hosts,
    project_root,
    read_event,
)

WRITE_TOOLS = frozenset({"Write", "Edit", "MultiEdit"})
STATE_ENV = "GATEWAY_GUARD_STATE_DIR"
STATE_NAME = "gateway_guard.error"
SKIPPED_PREFIXES = (".claude/", ".venv/")


def new_texts(event: dict[str, Any]) -> list[str]:
    tool_input = event.get("tool_input") or {}
    if event.get("tool_name") == "Write":
        return [str(tool_input.get("content", ""))]
    if event.get("tool_name") == "Edit":
        return [str(tool_input.get("new_string", ""))]
    return [str(edit.get("new_string", "")) for edit in tool_input.get("edits", [])]


def relative_path(event: dict[str, Any], root: Path) -> str | None:
    raw = (event.get("tool_input") or {}).get("file_path")
    if not raw:
        return None
    try:
        return Path(raw).resolve().relative_to(root).as_posix()
    except ValueError:
        return None


def is_app_code(rel: str) -> bool:
    name = Path(rel).name
    is_test = name.startswith("test_") or name.endswith("_test.py")
    return rel.endswith(".py") and not is_test and not rel.startswith(SKIPPED_PREFIXES)


def gateway_prefixes(factory: str) -> tuple[str, ...]:
    folder = Path(factory).parent.as_posix() if factory else ""
    return () if folder in ("", ".") else (folder + "/",)


def problem_kinds(
    text: str, rel: str, config: dict[str, Any], rules: ImportRules, http_exempt: tuple[str, ...]
) -> list[str]:
    factory = str(config["gateway_factory"])
    kinds = []
    if rules.has_provider_import(text) and rel != factory:
        kinds.append("provider-import")
    if off_allowlist(text, config["hosts"]):
        kinds.append("url-host-off-allowlist")
    if rules.has_http_client(text) and not rel.startswith((*gateway_prefixes(factory), *http_exempt)):
        kinds.append("http-client-outside-gateway")
    return kinds


def decide(event: dict[str, Any], config: dict[str, Any], root: Path) -> str:
    rel = relative_path(event, root)
    if event.get("tool_name") not in WRITE_TOOLS or rel is None or not is_app_code(rel):
        return ""
    rules = load_import_rules(root)
    exempt = load_http_exempt_paths(root)
    found = {kind for text in new_texts(event) for kind in problem_kinds(text, rel, config, rules, exempt)}
    if not found:
        return ""
    return block(
        f"One model door. Blocked kinds: {', '.join(sorted(found))}. File: {rel}. "
        "Use the gateway for every model call; hosts come from `allowed_hosts` and the routes "
        "named in devkit.toml."
    )


def _marker() -> Path:
    return error_marker(STATE_ENV, STATE_NAME)


def main() -> int:
    root = project_root()
    try:
        config = load_config(root)
        config["hosts"] = permitted_hosts(config, root)
        out = decide(read_event(), config, root)
        _marker().unlink(missing_ok=True)
    except Exception as exc:  # noqa: BLE001
        out = fail_closed_once(_marker(), "gateway_guard", exc, "Retry the write once.")
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
