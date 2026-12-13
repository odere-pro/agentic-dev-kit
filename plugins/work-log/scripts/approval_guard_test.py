from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PLANTED_PERSON = "planted-person-xyz"
TARGET = "app/spec/acceptance.yaml"
OLD_PYTHON = (
    "import runpy, sys; sys.version_info = (3, 9, 6); sys.modules['tomllib'] = None; "
    "runpy.run_path(sys.argv[1], run_name='__main__')"
)
BASE = (
    "requirements:\n"
    "  - id: AB-M1\n"
    "    given: a file\n"
    "    then: one result\n"
    '    approved_by: ""\n'
    '    approved_on: ""\n'
    "  - id: AB-M2\n"
    "    given: a list\n"
    "    then: a count\n"
    "    approved_by: owner-1\n"
    "    approved_on: 2026-12-01\n"
)


def _run(
    event: Mapping[str, object] | None, project: Path, raw: str | None = None, **env: str
) -> subprocess.CompletedProcess[str]:
    full = {k: v for k, v in os.environ.items() if k not in ("APPROVAL_GUARD_ROOT", "CLAUDE_PROJECT_DIR")}
    full.update({"APPROVAL_GUARD_STATE_DIR": str(project / "state"), "APPROVAL_GUARD_ROOT": str(project), **env})
    (project / "state").mkdir(exist_ok=True)
    return subprocess.run(
        [sys.executable, str(HERE / "approval_guard.py")],
        input=raw if raw is not None else json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
        env=full,
    )


def _out(event: Mapping[str, object] | None, project: Path, raw: str | None = None, **env: str) -> str:
    return _run(event, project, raw, **env).stdout


def _target(project: Path, rel: str = TARGET) -> Path:
    path = project / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(BASE)
    return path


def _edit(path: Path, old: str, new: str, tool: str = "Edit") -> dict[str, object]:
    edit = {"old_string": old, "new_string": new}
    body = {"edits": [edit]} if tool == "MultiEdit" else edit
    return {"tool_name": tool, "tool_input": {"file_path": str(path), **body}}


def _blocked(out: str) -> str:
    answer = json.loads(out)
    assert answer["decision"] == "block"
    return str(answer["reason"])


@pytest.mark.req("WL-09")
@pytest.mark.parametrize("tool", ["Edit", "MultiEdit"])
@pytest.mark.parametrize("field", ["approved_by", "approved_on"])
def test_an_agent_edit_of_an_approval_field_blocks(tool: str, field: str, tmp_path: Path) -> None:
    path = _target(tmp_path)
    event = _edit(path, f'    {field}: ""\n', f"    {field}: {PLANTED_PERSON}\n", tool)
    reason = _blocked(_out(event, tmp_path))
    assert "approval-edit" in reason and PLANTED_PERSON not in reason


@pytest.mark.req("WL-09")
def test_clearing_an_existing_approval_blocks(tmp_path: Path) -> None:
    path = _target(tmp_path)
    assert "approval-edit" in _blocked(_out(_edit(path, "approved_by: owner-1", 'approved_by: ""'), tmp_path))


@pytest.mark.req("WL-09")
def test_a_write_that_sets_an_approval_blocks(tmp_path: Path) -> None:
    path = _target(tmp_path)
    content = BASE.replace('approved_by: ""', f"approved_by: {PLANTED_PERSON}")
    event = {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": content}}
    reason = _blocked(_out(event, tmp_path))
    assert "approval-edit" in reason and PLANTED_PERSON not in reason


@pytest.mark.req("WL-09")
def test_a_write_that_keeps_the_approvals_passes(tmp_path: Path) -> None:
    path = _target(tmp_path)
    event = {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": BASE.replace("a count", "n")}}
    assert _out(event, tmp_path) == ""


@pytest.mark.req("WL-09")
def test_a_new_requirement_with_empty_approvals_passes(tmp_path: Path) -> None:
    path = _target(tmp_path)
    new = '  - id: AB-M3\n    given: x\n    approved_by: ""\n    approved_on: ""\n'
    event = {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": BASE + new}}
    assert _out(event, tmp_path) == ""


@pytest.mark.req("WL-09")
def test_an_edit_of_other_fields_passes(tmp_path: Path) -> None:
    path = _target(tmp_path)
    assert _out(_edit(path, "then: one result", "then: two results"), tmp_path) == ""


@pytest.mark.req("WL-09")
def test_a_file_that_does_not_match_the_setting_passes(tmp_path: Path) -> None:
    other = _target(tmp_path, "notes/acceptance.yaml")
    assert _out(_edit(other, '    approved_by: ""\n', f"    approved_by: {PLANTED_PERSON}\n"), tmp_path) == ""


@pytest.mark.req("WL-09")
def test_other_tools_pass(tmp_path: Path) -> None:
    path = _target(tmp_path)
    assert _out({"tool_name": "Read", "tool_input": {"file_path": str(path)}}, tmp_path) == ""


@pytest.mark.req("WL-09")
def test_the_guarded_path_comes_from_devkit_toml(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[worklog]\nacceptance = "{app}/intent.yaml"\n')
    moved = _target(tmp_path, "app/intent.yaml")
    old = _target(tmp_path)
    edit = (' approved_by: ""\n', f" approved_by: {PLANTED_PERSON}\n")
    assert "approval-edit" in _blocked(_out(_edit(moved, *edit), tmp_path))
    assert _out(_edit(old, *edit), tmp_path) == ""


@pytest.mark.req("WL-09")
def test_app_matches_one_folder_only(tmp_path: Path) -> None:
    deep = _target(tmp_path, "a/b/spec/acceptance.yaml")
    assert _out(_edit(deep, '    approved_by: ""\n', "    approved_by: x\n"), tmp_path) == ""


@pytest.mark.req("WL-10")
def test_the_root_falls_back_to_the_project_dir(tmp_path: Path) -> None:
    path = _target(tmp_path)
    event = _edit(path, '    approved_by: ""\n', "    approved_by: x\n")
    env = {k: v for k, v in os.environ.items() if k != "APPROVAL_GUARD_ROOT"}
    env.update({"CLAUDE_PROJECT_DIR": str(tmp_path), "APPROVAL_GUARD_STATE_DIR": str(tmp_path)})
    done = subprocess.run(
        [sys.executable, str(HERE / "approval_guard.py")],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
        env=env,
        cwd="/",
    )
    assert "approval-edit" in _blocked(done.stdout)


@pytest.mark.req("WL-10")
def test_a_relative_path_resolves_against_the_root(tmp_path: Path) -> None:
    _target(tmp_path)
    event = {
        "tool_name": "Edit",
        "tool_input": {"file_path": TARGET, "old_string": 'approved_by: ""', "new_string": "approved_by: x"},
    }
    assert "approval-edit" in _blocked(_out(event, tmp_path))


@pytest.mark.req("WL-10")
def test_a_hook_error_blocks_one_time_only(tmp_path: Path) -> None:
    assert json.loads(_out(None, tmp_path, raw="[1]"))["decision"] == "block"
    assert _out(None, tmp_path, raw="[1]") == ""


@pytest.mark.req("WL-10")
def test_the_plugin_has_its_own_hooklib() -> None:
    assert (HERE / "hooklib.py").is_file()


@pytest.mark.req("WL-11")
def test_hooks_json_wires_stop_and_the_guard() -> None:
    hooks = json.loads((HERE.parent / "hooks" / "hooks.json").read_text())["hooks"]
    stop = hooks["Stop"][0]["hooks"][0]["command"]
    pre = hooks["PreToolUse"][0]
    assert stop == 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/activity.py"'
    assert pre["matcher"] == "Write|Edit|MultiEdit"
    assert pre["hooks"][0]["command"] == 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/approval_guard.py"'


@pytest.mark.req("WL-13")
def test_a_python_older_than_3_11_blocks_with_a_clear_reason(tmp_path: Path) -> None:
    event = {"tool_name": "Write", "tool_input": {"file_path": TARGET, "content": BASE}}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path)}
    done = subprocess.run(
        [sys.executable, "-c", OLD_PYTHON, str(HERE / "approval_guard.py")],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert done.returncode == 0 and done.stderr == ""
    out = json.loads(done.stdout)
    assert out["decision"] == "block" and out["reason"].startswith("approval_guard: python-too-old:")
    assert "Put Python 3.11+ first on PATH." in out["reason"]
