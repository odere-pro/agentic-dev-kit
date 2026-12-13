from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_testkit import (
    HOSTED_HOST,
    LOCAL_HOST,
    ROGUE_HOST,
    default_models,
    reason_of,
    run_hook,
    run_on_old_python,
    url,
)

PLANTED_VALUE = "planted-value-123"
KEY_VAR = "ANTHROPIC" + "_API_KEY"
TOML = '[regcheck]\nmodels = "models.yaml"\nallowed_hosts = ["example.com", "127.0.0.1"]\n'
MakeRoot = Callable[..., Path]


def _run(command: str | None, root: Path, state: Path, raw: str | None = None, via: str = "GATEWAY_GUARD_ROOT") -> str:
    event = {"tool_name": "Bash", "tool_input": {"command": command}}
    return run_hook("command_guard.py", event, root, state, raw, via)


@pytest.mark.req("GG-11")
def test_a_host_off_the_allowlist_blocks_and_names_devkit_toml(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    reason = reason_of(_run(f"python client.py {url(ROGUE_HOST)}", root, state))
    assert "host-off-allowlist" in reason and "devkit.toml" in reason and ROGUE_HOST not in reason


@pytest.mark.req("GG-11")
@pytest.mark.parametrize("host", ["example.com", "127.0.0.1"])
def test_every_host_from_devkit_toml_passes(make_root: MakeRoot, state: Path, host: str) -> None:
    root = make_root(TOML)
    assert _run(f"python client.py {url(host)}", root, state) == ""
    assert _run(f"python client.py {host}/v1/chat", root, state) == ""


@pytest.mark.req("GG-11")
def test_a_bare_host_off_the_allowlist_blocks(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    for text in (f"python client.py {ROGUE_HOST}/v1/chat", f"python client.py {ROGUE_HOST}:8080"):
        reason = reason_of(_run(text, root, state))
        assert "host-off-allowlist" in reason and ROGUE_HOST not in reason


@pytest.mark.req("GG-08")
def test_route_hosts_of_the_models_file_pass_in_a_command(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML, default_models())
    for host in (LOCAL_HOST, HOSTED_HOST):
        assert _run(f"python client.py {url(host)}", root, state) == ""
    assert "host-off-allowlist" in reason_of(_run(f"python client.py {url(ROGUE_HOST)}", root, state))


@pytest.mark.req("GG-08")
def test_every_chain_host_passes_when_the_chain_models_use_declared_routes(make_root: MakeRoot, state: Path) -> None:
    chain = "chains:\n  triage:\n    - local/model\n    - hosted/model\n"
    root = make_root(TOML, default_models() + chain)
    assert _run(f"python client.py {HOSTED_HOST}/api/v1", root, state) == ""


@pytest.mark.req("GG-11")
@pytest.mark.parametrize(
    "command",
    [
        "sed -n '/\\[tool.pytest/p' pyproject.toml",
        "sed -n '/tool.pytest/,/^$/p' pyproject.toml",
        "python client.py --out data/run.v1/out.json .venv/bin/python",
        "cat report.json/",
        "python -m pkg.module.sub --flag",
        "pytest pkg/test_mod.py::test_one",
    ],
)
def test_sed_addresses_file_names_and_module_names_are_not_hosts(
    make_root: MakeRoot, state: Path, command: str
) -> None:
    root = make_root(TOML)
    assert _run(command, root, state) == ""


@pytest.mark.req("GG-11")
@pytest.mark.parametrize(
    "command",
    [
        f"python -c \"import os; os.environ['{KEY_VAR}'] = '{PLANTED_VALUE}'\"",
        f"{KEY_VAR}={PLANTED_VALUE} python script.py",
        f"python3 -c \"import os; os.putenv('{KEY_VAR}', '{PLANTED_VALUE}')\"",
        f"uv run python run.py && export {KEY_VAR}={PLANTED_VALUE}",
    ],
)
def test_setting_a_provider_key_in_a_python_call_blocks_without_text(
    make_root: MakeRoot, state: Path, command: str
) -> None:
    root = make_root(TOML)
    reason = reason_of(_run(command, root, state))
    assert "provider-key-set" in reason
    for planted in (PLANTED_VALUE, KEY_VAR, "python", "putenv"):
        assert planted not in reason


@pytest.mark.req("GG-11")
@pytest.mark.parametrize("command", ["make check", "git status", f"echo {KEY_VAR}", 'python -c "print(1 == 1)"'])
def test_ordinary_commands_pass(make_root: MakeRoot, state: Path, command: str) -> None:
    root = make_root(TOML)
    assert _run(command, root, state) == ""


@pytest.mark.req("GG-11")
def test_other_tools_pass(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    event = json.dumps({"tool_name": "Read", "tool_input": {"command": url(ROGUE_HOST)}})
    assert _run(None, root, state, raw=event) == ""


@pytest.mark.req("GG-04")
def test_no_devkit_toml_uses_the_reg_check_default_hosts(make_root: MakeRoot, state: Path) -> None:
    root = make_root(None)
    assert _run(f"python client.py {url('example.se')}", root, state) == ""
    assert "host-off-allowlist" in reason_of(_run(f"python client.py {url(ROGUE_HOST)}", root, state))


@pytest.mark.req("GG-03")
@pytest.mark.parametrize("via", ["GATEWAY_GUARD_ROOT", "CLAUDE_PROJECT_DIR", "cwd"])
def test_the_root_comes_from_the_env_variables_then_the_current_folder(
    make_root: MakeRoot, state: Path, via: str
) -> None:
    root = make_root('[regcheck]\nallowed_hosts = ["only.example.org"]\n')
    assert "host-off-allowlist" in reason_of(_run(f"python x.py {url('example.com')}", root, state, via=via))


@pytest.mark.req("GG-06")
def test_a_wrong_type_blocks_one_time_only_and_names_the_key(make_root: MakeRoot, state: Path) -> None:
    root = make_root('[regcheck]\nallowed_hosts = "example.com"\n')
    reason = reason_of(_run("make check", root, state))
    assert "allowed_hosts" in reason and "devkit.toml" in reason
    assert _run("make check", root, state) == ""


@pytest.mark.req("GG-06")
def test_a_hook_error_blocks_one_time_only(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    assert json.loads(_run(None, root, state, raw="[1]"))["decision"] == "block"
    assert _run(None, root, state, raw="[1]") == ""


@pytest.mark.req("GG-06")
def test_a_clean_call_after_an_error_is_judged_on_its_own(make_root: MakeRoot, state: Path) -> None:
    root = make_root(TOML)
    _run(None, root, state, raw="[1]")
    assert _run("make check", root, state) == ""
    assert "host-off-allowlist" in reason_of(_run(f"python x.py {url(ROGUE_HOST)}", root, state))
    assert json.loads(_run(None, root, state, raw="[1]"))["decision"] == "block"


@pytest.mark.req("GG-12")
@pytest.mark.parametrize(
    ("script", "event"),
    [
        ("command_guard.py", {"tool_name": "Bash", "tool_input": {"command": "ls"}}),
        ("gateway_guard.py", {"tool_name": "Write", "tool_input": {"file_path": "app/x.py", "content": ""}}),
    ],
)
def test_a_python_older_than_3_11_blocks_with_a_clear_reason(script: str, event: object, tmp_path: Path) -> None:
    done = run_on_old_python(script, event, tmp_path)
    assert done.returncode == 0 and done.stderr == ""
    out = json.loads(done.stdout)
    assert out["decision"] == "block"
    assert out["reason"].startswith(f"{script[:-3]}: python-too-old:")
    assert "Put Python 3.11+ first on PATH." in out["reason"]
