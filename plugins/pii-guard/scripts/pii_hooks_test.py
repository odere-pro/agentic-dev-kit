# pii-scan: synthetic
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import read_pii_guard  # noqa: E402

from devkit_privacy.pnr import with_check_digit  # noqa: E402

pytestmark = pytest.mark.req("SH-HOOKS")
EMAIL_BUILT_AT_RUNTIME = "a.person" + "@example.se"
EMAIL = EMAIL_BUILT_AT_RUNTIME
PHONE = "070-123 " + "45 67"
PNR = with_check_digit("811218987")
PASTED_PNR = {
    "space": f"{PNR[:6]} {PNR[6:]}",
    "en dash": f"{PNR[:6]}\u2013{PNR[6:]}",
    "tab": f"{PNR[:6]}\t{PNR[6:]}",
}
VALUES = {"email": EMAIL, "phone": PHONE, "pnr": PNR}


def _hook(name: str, event: object) -> dict[str, object] | None:
    p = subprocess.run(
        [sys.executable, str(HERE / name)], input=json.dumps(event), capture_output=True, text=True, check=True
    )
    return json.loads(p.stdout) if p.stdout.strip() else None


def _deny_reason(out: dict[str, object] | None) -> str:
    assert out is not None
    hso = out["hookSpecificOutput"]
    assert isinstance(hso, dict) and hso["permissionDecision"] == "deny"
    return str(hso["permissionDecisionReason"])


def test_prompt_with_pii_is_blocked_before_the_model() -> None:
    out = _hook("prompt_pii_guard.py", {"prompt": f"check this note, mail {EMAIL}"})
    assert out and out["decision"] == "block" and "email" in str(out["reason"])
    assert "a.person" not in json.dumps(out)


@pytest.mark.parametrize("name", PASTED_PNR)
def test_prompt_with_a_pasted_personal_number_is_blocked(name: str) -> None:
    out = _hook("prompt_pii_guard.py", {"prompt": f"check the case of {PASTED_PNR[name]}"})
    blocked = out is not None and out["decision"] == "block" and "pnr" in str(out["reason"])
    leaked = PNR[6:] in json.dumps(out)
    assert blocked and not leaked, name


@pytest.mark.parametrize("name", PASTED_PNR)
def test_read_of_a_file_with_a_pasted_personal_number_is_denied(tmp_path: Path, name: str) -> None:
    f = tmp_path / "notes.md"
    f.write_text(f"case {PASTED_PNR[name]}\n", encoding="utf-8")
    reason = _deny_reason(_hook("read_pii_guard.py", {"tool_name": "Read", "tool_input": {"file_path": str(f)}}))
    named = "pnr" in reason and PNR[6:] not in reason
    assert named, name


@pytest.mark.parametrize("name", PASTED_PNR)
def test_write_of_a_pasted_personal_number_is_denied(tmp_path: Path, name: str) -> None:
    tool_input = {"file_path": str(tmp_path / "notes.md"), "content": f"case {PASTED_PNR[name]}\n"}
    reason = _deny_reason(_hook("pii_guard.py", {"tool_name": "Write", "tool_input": tool_input}))
    named = "pnr" in reason and PNR[6:] not in reason
    assert named, name


def test_prompt_without_pii_passes() -> None:
    assert _hook("prompt_pii_guard.py", {"prompt": "implement REQ-6, see extract@v1.md"}) is None


def test_prompt_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "prompt_pii_guard.py")],
        input="not json",
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(p.stdout)["decision"] == "block"


def test_read_of_file_with_pii_is_denied(tmp_path: Path) -> None:
    f = tmp_path / "notes.md"
    f.write_text(f"call {PHONE}\n")
    assert "phone" in _deny_reason(
        _hook("read_pii_guard.py", {"tool_name": "Read", "tool_input": {"file_path": str(f)}})
    )


def test_read_of_synthetic_data_is_allowed(tmp_path: Path) -> None:
    f = tmp_path / "app/data/synthetic/t.jsonl"
    f.parent.mkdir(parents=True)
    f.write_text(EMAIL)
    assert _hook("read_pii_guard.py", {"tool_name": "Read", "tool_input": {"file_path": str(f)}}) is None


def test_shell_cat_of_file_with_pii_is_denied(tmp_path: Path) -> None:
    f = tmp_path / "dump.txt"
    f.write_text(EMAIL)
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "cat dump.txt | head -5"}}
    assert "email" in _deny_reason(_hook("read_pii_guard.py", event))


def test_shell_command_naming_no_file_passes(tmp_path: Path) -> None:
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "make test-fast"}}
    assert _hook("read_pii_guard.py", event) is None


def test_files_in_command_parses_pipes_and_flags(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    found = read_pii_guard.files_in_command("grep -n x a.txt && wc -l b.txt", tmp_path)
    assert [p.name for p in found] == ["a.txt"]


def test_long_heredoc_command_is_not_mistaken_for_a_file(tmp_path: Path) -> None:
    command = "cat > out.py <<'E'\n" + "x = 1\n" * 2000 + "E\nsed -n 1p " + "y" * 5000
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": command}}
    assert _hook("read_pii_guard.py", event) is None


def test_read_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "read_pii_guard.py")], input="[]", capture_output=True, text=True, check=True
    )
    assert json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_tool_output_with_pii_alerts_user_and_model() -> None:
    event = {"tool_name": "Bash", "tool_input": {"command": "python demo.py"}, "tool_response": {"stdout": EMAIL}}
    out = _hook("output_pii_alert.py", event)
    assert out and out["decision"] == "block" and "email" in str(out["systemMessage"])
    assert "a.person" not in json.dumps(out)


@pytest.mark.parametrize("name", PASTED_PNR)
def test_output_with_a_pasted_personal_number_alerts(name: str) -> None:
    response = {"stdout": f"case {PASTED_PNR[name]} ok", "stderr": ""}
    out = _hook("output_pii_alert.py", {"tool_name": "Bash", "tool_response": response})
    alerted = out is not None and out["decision"] == "block" and "pnr" in str(out["systemMessage"])
    leaked = PNR[6:] in json.dumps(out)
    assert alerted and not leaked, name


def _output_alerts(response: object, kind: str) -> bool:
    out = _hook("output_pii_alert.py", {"tool_name": "Bash", "tool_response": response})
    leaked = VALUES[kind] in json.dumps(out)
    return out is not None and out["decision"] == "block" and kind in str(out["systemMessage"]) and not leaked


@pytest.mark.parametrize("kind", VALUES)
def test_a_value_at_the_start_of_a_line_of_stdout_alerts(kind: str) -> None:
    alerted = _output_alerts({"stdout": f"row 1\n{VALUES[kind]}\nrow 3", "stderr": ""}, kind)
    assert alerted, kind


@pytest.mark.parametrize("kind", VALUES)
def test_a_value_at_the_start_of_a_line_of_a_nested_field_alerts(kind: str) -> None:
    diff = {"files": [{"hunks": [{"lines": [f" row 1\n{VALUES[kind]}\n row 3"]}]}]}
    alerted = _output_alerts({"stdout": "3 passed", "bashEditDiff": diff}, kind)
    assert alerted, kind


@pytest.mark.parametrize("kind", VALUES)
def test_a_value_in_a_key_of_the_output_alerts(kind: str) -> None:
    alerted = _output_alerts({"rows": [{VALUES[kind]: "open"}]}, kind)
    assert alerted, kind


def test_a_personal_number_as_a_json_number_alerts() -> None:
    alerted = _output_alerts({"rows": [{"id": int(PNR)}]}, "pnr")
    assert alerted


MARKED_OUTPUT = {
    "a read of a marked file": {"file": {"filePath": "/r/a.py", "content": f"# pii-scan: synthetic\n{EMAIL}\n"}},
    "a marker after the third line": {"stdout": f"a\nb\nc\n# pii-scan: synthetic\n{EMAIL}"},
    "a marker in a different field": {"stdout": EMAIL, "stderr": "# pii-scan: synthetic"},
}


@pytest.mark.parametrize("name", MARKED_OUTPUT)
def test_a_marker_in_any_place_of_the_output_fields_is_quiet(name: str) -> None:
    quiet = _hook("output_pii_alert.py", {"tool_name": "Bash", "tool_response": MARKED_OUTPUT[name]}) is None
    assert quiet, name


def test_a_marker_after_the_third_line_of_a_plain_text_output_does_not_stop_the_alert() -> None:
    alerted = _output_alerts(f"a\nb\nc\n# pii-scan: synthetic\n{EMAIL}", "email")
    assert alerted


def test_output_from_synthetic_paths_is_quiet() -> None:
    event = {"tool_name": "Read", "tool_input": {"file_path": "/r/app/data/synthetic/t.jsonl"}, "tool_response": EMAIL}
    assert _hook("output_pii_alert.py", event) is None


def test_clean_output_is_quiet() -> None:
    event = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": "a.py b.py"}}
    assert _hook("output_pii_alert.py", event) is None


def _bash_event_with_diff(line: str) -> dict[str, object]:
    response = {"stdout": "3 passed", "stderr": "", "bashEditDiff": [{"lines": ["+", line, " def test_a():"]}]}
    return {"tool_name": "Bash", "tool_input": {"command": "make test"}, "tool_response": response}


@pytest.mark.parametrize("sign", ["+", "-"])
def test_a_decorator_in_the_edit_diff_of_a_command_is_quiet(sign: str) -> None:
    assert _hook("output_pii_alert.py", _bash_event_with_diff(sign + "@pytest.mark.parametrize")) is None


@pytest.mark.parametrize("sign", ["+", "-"])
def test_an_email_in_the_edit_diff_of_a_command_alerts(sign: str) -> None:
    out = _hook("output_pii_alert.py", _bash_event_with_diff(sign + EMAIL))
    assert out and out["decision"] == "block" and "email" in str(out["systemMessage"])
    assert "a.person" not in json.dumps(out)


def test_a_decorator_on_a_context_line_of_grep_is_quiet() -> None:
    response = {"stdout": "11:import pytest\n12-@pytest.mark.req\n13:def test_a():\n--", "stderr": ""}
    assert _hook("output_pii_alert.py", {"tool_name": "Bash", "tool_response": response}) is None


@pytest.mark.parametrize("sign", ["-", ":"])
def test_an_email_after_a_line_number_of_grep_alerts(sign: str) -> None:
    alerted = _output_alerts({"stdout": f"11:row\n12{sign}{EMAIL}\n", "stderr": ""}, "email")
    assert alerted, sign


def _write_event(path: str, content: str) -> dict[str, object]:
    return {"tool_name": "Write", "tool_input": {"file_path": path, "content": content}}


def test_write_of_pii_outside_synthetic_is_denied_with_kinds_only() -> None:
    reason = _deny_reason(_hook("pii_guard.py", _write_event("/r/app/src/a.py", f"x = '{EMAIL}'")))
    assert "email" in reason and "a.person" not in reason


def test_write_into_synthetic_data_is_allowed() -> None:
    assert _hook("pii_guard.py", _write_event("/r/app/data/synthetic/t.jsonl", EMAIL)) is None


def test_edit_payload_is_checked() -> None:
    event = {"tool_name": "Edit", "tool_input": {"file_path": "/r/a.md", "new_string": f"ring {PHONE}"}}
    assert "phone" in _deny_reason(_hook("pii_guard.py", event))


def test_write_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "pii_guard.py")], input="[1, 2]", capture_output=True, text=True, check=True
    )
    assert json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_project_allowlist_and_folders_come_from_devkit_toml(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[privacy]\nallowed_dirs = [["seed", "fake"]]\nallowlist = "ok.txt"\n')
    (tmp_path / "ok.txt").write_text(EMAIL + "\n")
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path)}

    def run(event: dict[str, object]) -> str:
        p = subprocess.run(
            [sys.executable, str(HERE / "pii_guard.py")],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return p.stdout

    assert run(_write_event(f"{tmp_path}/docs/a.md", f"contact {EMAIL}")) == ""
    assert run(_write_event(f"{tmp_path}/seed/fake/x.txt", PHONE)) == ""
    assert "phone" in run(_write_event(f"{tmp_path}/data/synthetic/x.txt", PHONE))


def test_redirect_target_is_a_write_not_a_read(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text(f"call {PHONE}\n")
    (tmp_path / "in.md").write_text("clean")
    found = read_pii_guard.files_in_command("cat > notes.md && cat in.md >> notes.md", tmp_path)
    assert [p.name for p in found] == ["in.md"]
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "cat notes.md"}}
    assert "phone" in _deny_reason(_hook("read_pii_guard.py", event))
