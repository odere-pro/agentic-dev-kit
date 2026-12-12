"""The plugin ships its files, wires its hooks and keeps its scripts to the standard library."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
SCRIPTS = PLUGIN / "scripts"
HOOK_SCRIPTS = ["gateway_guard", "command_guard", "import_rules", "route_hosts", "hooklib"]
OWN_MODULES = {*HOOK_SCRIPTS}


@pytest.mark.req("GG-01")
def test_the_plugin_has_its_files_and_each_script_has_a_test() -> None:
    manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "gateway-guard" and manifest["version"] == "0.3.1"
    assert manifest["license"] == "MIT" and manifest["author"]["name"] == "odere-pro"
    assert (PLUGIN / "README.md").is_file()
    for name in ("gateway_guard", "command_guard", "import_rules", "route_hosts"):
        assert (SCRIPTS / f"{name}.py").is_file() and (SCRIPTS / f"{name}_test.py").is_file()
    assert (SCRIPTS / "hooklib.py").is_file()


@pytest.mark.req("GG-02")
def test_hooks_json_wires_the_two_guards_with_a_ten_second_timeout() -> None:
    hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert set(hooks) == {"PreToolUse"}
    wired = {g["matcher"]: g["hooks"] for g in hooks["PreToolUse"]}
    assert set(wired) == {"Write|Edit|MultiEdit", "Bash"}
    for matcher, script in (("Write|Edit|MultiEdit", "gateway_guard.py"), ("Bash", "command_guard.py")):
        (entry,) = wired[matcher]
        assert entry["command"] == f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/{script}"'
        assert entry["timeout"] == 10 and entry["type"] == "command"
    for tool in ("Write", "Edit", "MultiEdit"):
        assert re.fullmatch("Write|Edit|MultiEdit", tool)


@pytest.mark.req("GG-03")
def test_the_hooks_import_the_standard_library_and_their_own_folder_only() -> None:
    stdlib = set(sys.stdlib_module_names)
    for name in HOOK_SCRIPTS:
        text = (SCRIPTS / f"{name}.py").read_text(encoding="utf-8")
        for module in re.findall(r"^(?:from|import)\s+([A-Za-z_][\w]*)", text, re.M):
            assert module in stdlib or module in OWN_MODULES, f"{name} imports {module}"


@pytest.mark.req("GG-03")
def test_each_script_stays_under_the_size_limit() -> None:
    for path in SCRIPTS.glob("*.py"):
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 300, path.name
