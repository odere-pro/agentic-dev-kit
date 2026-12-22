from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from hooklib import policy, read_event, say


def _strings(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [s for key, item in value.items() for s in (str(key), *_strings(item))]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    return [] if value is None else [str(value)]


def _kinds(response: Any) -> list[str]:
    pol = policy()
    from devkit_privacy.policy import MARKER

    text = "\n".join(_strings(response))
    if MARKER in text and not isinstance(response, str):
        return []
    return pol.kinds_in(text)


def _only_synthetic(tool_input: dict[str, Any]) -> bool:
    targets = [str(tool_input.get(k, "")) for k in ("file_path", "path", "command") if tool_input.get(k)]
    pol = policy()
    return bool(targets) and all(
        pol.allowed_path(Path(t)) or ("data/synthetic" in t and ".." not in t) for t in targets
    )


def decide(event: dict[str, Any]) -> str:
    tool_input = event.get("tool_input") or {}
    if _only_synthetic(tool_input):
        return ""
    kinds = _kinds(event.get("tool_response"))
    if not kinds:
        return ""
    tool = event.get("tool_name", "tool")
    return json.dumps(
        {
            "decision": "block",
            "reason": (
                f"The {tool} output holds PII-shaped text ({say(kinds)}). Do not repeat, store, send or "
                "summarise those values. Continue with tokens like [PNR-1] and tell the user where it came from."
            ),
            "systemMessage": f"PII alert: {tool} output held {say(kinds)}. Claude was told not to use the values.",
        }
    )


def main() -> int:
    try:
        out = decide(read_event())
    except Exception as exc:  # noqa: BLE001 - alert on failure too
        out = json.dumps({"systemMessage": f"output_pii_alert failed ({type(exc).__name__}); output was not checked"})
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
