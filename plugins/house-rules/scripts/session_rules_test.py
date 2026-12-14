# pii-scan: synthetic
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("HOUSE-RULES")
HERE = Path(__file__).resolve().parent


def test_session_start_adds_both_rule_files_as_context() -> None:
    p = subprocess.run([sys.executable, str(HERE / "session_rules.py")], capture_output=True, text=True, check=True)
    out = json.loads(p.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    text = out["additionalContext"]
    assert "Code before model" in text and "Simplified Technical English" in text
    assert len(text) <= 10_000


def test_hook_wiring_runs_this_script() -> None:
    hooks = json.loads((HERE.parent / "hooks/hooks.json").read_text())["hooks"]
    command = hooks["SessionStart"][0]["hooks"][0]["command"]
    assert command.endswith('/scripts/session_rules.py"') and "${CLAUDE_PLUGIN_ROOT}" in command


@pytest.mark.req("HR-25")
def test_session_start_adds_the_four_subtly_wrong_items() -> None:
    p = subprocess.run([sys.executable, str(HERE / "session_rules.py")], capture_output=True, text=True, check=True)
    text = json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]
    for item in ("Dates and time zones", "Empty lists", "Label drift", "Key fallback"):
        assert item in text
    assert len(text) <= 10_000


@pytest.mark.req("HR-24")
def test_subtly_wrong_rule_has_four_numbered_items_and_no_project_names() -> None:
    text = (HERE.parent / "rules/subtly-wrong.md").read_text(encoding="utf-8")
    items = [ln for ln in text.splitlines() if ln[:2] in {"1.", "2.", "3.", "4."}]
    assert len(items) == 4
    assert not [ln for ln in text.splitlines() if ln[:2] == "5."]
    for word in ("FHIR", "audit.py", "models.yaml", "RESULTS.md"):
        assert word not in text


@pytest.mark.req("CS-01")
def test_session_rules_add_the_context_layers_below_the_limit() -> None:
    import session_rules

    text = session_rules.context()
    part = (HERE.parent / "rules" / "working.md").read_text(encoding="utf-8").split("## 8. Context layers", 1)[1]
    assert len("## 8. Context layers" + part.rstrip()) <= 600
    assert "Context layers" in text and "python -m devkit_context for <path>" in text
    assert [text.index(f"L{n} ") for n in range(5)] == sorted(text.index(f"L{n} ") for n in range(5))
    assert len(text) < session_rules.MAX_CHARS


@pytest.mark.req("CS-02")
def test_session_rules_tell_the_agent_to_stop_at_the_first_layer_that_answers() -> None:
    import session_rules

    text = session_rules.context()
    assert "Stop at the first layer that answers" in text and "read only that file" in text


@pytest.mark.req("CS-03")
def test_session_rules_say_a_record_is_not_a_rule() -> None:
    import session_rules

    assert "kind `record` tells what happened. It is not a rule" in session_rules.context()
