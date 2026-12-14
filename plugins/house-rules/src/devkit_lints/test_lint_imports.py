from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_lints import lint_imports
from devkit_lints.import_graph import modules

REPO = Path(__file__).resolve().parents[4]
HOOK = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guard.py"'


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _hooks(root: Path, plugin: str, *hooks: object) -> None:
    table = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": list(hooks)}]}}
    _write(root, f"plugins/{plugin}/hooks/hooks.json", json.dumps(table))


def _codes(root: Path, exempt: frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    return [(f.rel, f.code) for f in lint_imports.scan(root, exempt)]


def _plugin(root: Path, name: str = "p", body: str = "import json\n") -> None:
    _write(root, f"plugins/{name}/src/pkg_{name}/mod.py", body)
    _write(root, f"plugins/{name}/src/pkg_{name}/test_mod.py", f"from pkg_{name} import mod\n")


@pytest.mark.req("SO-05")
def test_a_clean_plugin_has_no_findings(tmp_path: Path) -> None:
    _plugin(tmp_path, body="import json\nfrom pathlib import Path\n")
    assert _codes(tmp_path) == []


@pytest.mark.req("SO-05")
@pytest.mark.parametrize(
    "line", ["import yaml\n", "from pydantic import BaseModel\n", "def f():\n    import requests\n"]
)
def test_a_third_party_import_is_found_even_inside_a_function(tmp_path: Path, line: str) -> None:
    _plugin(tmp_path, body=line)
    assert _codes(tmp_path) == [("plugins/p/src/pkg_p/mod.py", "IM-01")]


@pytest.mark.req("SO-05")
def test_test_files_fixtures_and_exempt_modules_may_use_test_tools(tmp_path: Path) -> None:
    _plugin(tmp_path, body="import json\n")
    _write(tmp_path, "plugins/p/src/pkg_p/test_more.py", "import pytest\nimport yaml\n")
    _write(tmp_path, "plugins/p/tests/fixtures/app/x.py", "import openai\n")
    _write(tmp_path, "plugins/p/evals/case/fixture/y.py", "import requests\n")
    _write(tmp_path, "plugins/p/src/pkg_p/plug.py", "import pytest\n")
    _write(tmp_path, "plugins/p/src/pkg_p/test_plug.py", "from pkg_p import plug\n")
    assert _codes(tmp_path, frozenset({"plugins/p/src/pkg_p/plug.py"})) == []


@pytest.mark.req("SO-05")
@pytest.mark.parametrize("line", ["from pkg_p import plug\n", "import pkg_p.plug\n", "from pkg_p.plug import run\n"])
def test_a_module_that_imports_an_exempt_module_is_found(tmp_path: Path, line: str) -> None:
    _plugin(tmp_path, body=line)
    _write(tmp_path, "plugins/p/src/pkg_p/plug.py", "import pytest\n")
    _write(tmp_path, "plugins/p/src/pkg_p/test_plug.py", "from pkg_p import plug\n")
    found = lint_imports.scan(tmp_path, frozenset({"plugins/p/src/pkg_p/plug.py"}))
    assert [(f.rel, f.code) for f in found] == [("plugins/p/src/pkg_p/mod.py", "IM-07")]
    assert "pkg_p.plug" in found[0].detail


@pytest.mark.req("SO-05")
def test_the_kit_packages_of_other_plugins_are_not_kit_code(tmp_path: Path) -> None:
    _plugin(tmp_path, "a")
    _plugin(tmp_path, "b", body="from pkg_a import mod\n")
    assert _codes(tmp_path) == [("plugins/b/src/pkg_b/mod.py", "IM-01")]


@pytest.mark.req("SO-05")
@pytest.mark.parametrize(
    "body",
    [
        "import socket\n",
        "from urllib.request import urlopen\n",
        "from urllib import request\n",
        "import http.client\n",
        "import pickle\n",
        "import ctypes\n",
        "eval('1')\n",
        "exec('x = 1')\n",
        "__import__('os')\n",
        "compile('x', 'f', 'exec')\n",
        "import socketserver\n",
        "import webbrowser\n",
        "import runpy\n",
        "from multiprocessing import Pool\n",
    ],
)
def test_network_unsafe_modules_and_dynamic_code_are_found(tmp_path: Path, body: str) -> None:
    _plugin(tmp_path, body=body)
    assert ("plugins/p/src/pkg_p/mod.py", "IM-03") in _codes(tmp_path)


@pytest.mark.req("SO-05")
def test_urllib_parse_is_allowed(tmp_path: Path) -> None:
    _plugin(tmp_path, body="from urllib.parse import urlparse\n")
    assert _codes(tmp_path) == []


@pytest.mark.req("SO-05")
def test_a_module_that_does_not_parse_is_found(tmp_path: Path) -> None:
    _plugin(tmp_path, body="def (:\n")
    assert _codes(tmp_path) == [("plugins/p/src/pkg_p/mod.py", "IM-06")]


def _hook_plugin(root: Path, guard: str) -> None:
    _write(root, "plugins/p/scripts/guard.py", guard)
    _write(root, "plugins/p/scripts/hooklib.py", "import json\n")
    _write(root, "plugins/p/scripts/guard_test.py", "import subprocess\nRUN = 'guard.py'\n")
    _write(root, "plugins/p/scripts/hooklib_test.py", "import hooklib\n")


@pytest.mark.req("SO-05")
@pytest.mark.parametrize(
    ("rel", "name"),
    [("plugins/p/scripts/helpers_test.py", "helpers_test"), ("plugins/p/scripts/tests/support.py", "tests.support")],
)
def test_a_test_or_support_module_that_a_hook_imports_is_checked(tmp_path: Path, rel: str, name: str) -> None:
    _hook_plugin(tmp_path, f"import hooklib\nimport {name}\n")
    _hooks(tmp_path, "p", {"type": "command", "command": HOOK, "timeout": 10})
    _write(tmp_path, rel, "import json\n")
    assert _codes(tmp_path) == []
    _write(tmp_path, rel, "import socket\nimport yaml\n")
    assert _codes(tmp_path) == [(rel, "IM-03"), (rel, "IM-01")]


@pytest.mark.req("SO-05")
@pytest.mark.parametrize(
    "body",
    ["import importlib\nimportlib.import_module('x')\n", "from importlib import import_module\nimport_module('x')\n"],
)
def test_hook_code_may_not_load_a_module_by_name(tmp_path: Path, body: str) -> None:
    _hook_plugin(tmp_path, "import hooklib\n")
    _hooks(tmp_path, "p", {"type": "command", "command": HOOK, "timeout": 10})
    _write(tmp_path, "plugins/p/scripts/hooklib.py", body)
    assert _codes(tmp_path) == [("plugins/p/scripts/hooklib.py", "IM-03")]
    _plugin(tmp_path, body=body)
    assert ("plugins/p/src/pkg_p/mod.py", "IM-03") not in _codes(tmp_path)


@pytest.mark.req("SO-05")
def test_hook_code_may_import_its_own_plugin_only(tmp_path: Path) -> None:
    _plugin(tmp_path, "other")
    _hook_plugin(tmp_path, "import hooklib\n")
    _hooks(tmp_path, "p", {"type": "command", "command": HOOK, "timeout": 10})
    assert _codes(tmp_path) == []
    _write(tmp_path, "plugins/p/scripts/hooklib.py", "from pkg_other import mod\n")
    assert _codes(tmp_path) == [("plugins/p/scripts/hooklib.py", "IM-01"), ("plugins/p/scripts/hooklib.py", "IM-02")]


@pytest.mark.req("SO-06")
@pytest.mark.parametrize(
    ("hook", "words"),
    [
        ({"type": "command", "command": "npx some-tool", "timeout": 10}, "not a python3 script"),
        ({"type": "command", "command": "bash -c 'curl x'", "timeout": 10}, "not a python3 script"),
        ({"type": "command", "command": HOOK.replace("guard", "gone"), "timeout": 10}, "does not exist"),
        ({"type": "command", "command": HOOK}, "timeout must be 1 to 10"),
        ({"type": "command", "command": HOOK, "timeout": 60}, "timeout must be 1 to 10"),
        ("not a table", "not a python3 script"),
    ],
)
def test_a_bad_hook_command_is_found(tmp_path: Path, hook: object, words: str) -> None:
    _hook_plugin(tmp_path, "import json\n")
    _hooks(tmp_path, "p", hook)
    found = lint_imports.scan(tmp_path)
    assert [f.code for f in found] == ["IM-04"] and words in found[0].detail


@pytest.mark.req("SO-06")
def test_a_hooks_file_that_does_not_parse_is_found(tmp_path: Path) -> None:
    _hook_plugin(tmp_path, "import json\n")
    _write(tmp_path, "plugins/p/hooks/hooks.json", "{not json")
    assert _codes(tmp_path) == [("plugins/p/hooks/hooks.json", "IM-04")]


@pytest.mark.req("SO-07")
def test_a_module_without_a_test_is_found(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/src/pkg_p/lonely.py", "X = 1\n")
    _write(tmp_path, "plugins/p/scripts/alone.py", "X = 1\n")
    assert _codes(tmp_path) == [("plugins/p/scripts/alone.py", "IM-05"), ("plugins/p/src/pkg_p/lonely.py", "IM-05")]


@pytest.mark.req("SO-07")
def test_a_test_counts_by_its_name_by_an_import_or_by_the_script_name(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/src/pkg_p/named.py", "X = 1\n")
    _write(tmp_path, "plugins/p/src/pkg_p/test_named.py", "X = 2\n")
    _write(tmp_path, "plugins/p/src/pkg_p/__init__.py", "from __future__ import annotations\n")
    _write(tmp_path, "plugins/p/scripts/run_me.py", "X = 1\n")
    _write(tmp_path, "plugins/p/scripts/flow_test.py", "SCRIPT = 'run_me.py'\n")
    assert _codes(tmp_path) == []


@pytest.mark.req("SO-07")
def test_a_package_init_with_code_needs_a_test_that_imports_the_package(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/src/pkg_p/__init__.py", "X = 1\n")
    assert _codes(tmp_path) == [("plugins/p/src/pkg_p/__init__.py", "IM-05")]
    _write(tmp_path, "plugins/p/src/pkg_p/test_init.py", "from pkg_p import X\n")
    assert _codes(tmp_path) == []


@pytest.mark.req("SO-05")
def test_modules_skips_tests_folders_and_files_outside_src_and_scripts(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/tests/test_x.py", "import pytest\n")
    _write(tmp_path, "plugins/p/workflows/tool.py", "import yaml\n")
    assert sorted(m.rel for m in modules(tmp_path)) == ["plugins/p/src/pkg_p/mod.py", "plugins/p/src/pkg_p/test_mod.py"]


@pytest.mark.req("SO-05")
def test_flat_src_modules_and_nested_scripts_are_scanned(tmp_path: Path) -> None:
    _write(tmp_path, "plugins/p/src/flat.py", "import yaml\n")
    _write(tmp_path, "plugins/p/src/test_flat.py", "import flat\n")
    _write(tmp_path, "plugins/p/scripts/sub/deep.py", "import socket\n")
    _write(tmp_path, "plugins/p/scripts/sub/deep_test.py", "from sub import deep\n")
    names = {m.rel: m.name for m in modules(tmp_path) if not m.is_test}
    assert names == {"plugins/p/src/flat.py": "flat", "plugins/p/scripts/sub/deep.py": "sub.deep"}
    assert _codes(tmp_path) == [("plugins/p/scripts/sub/deep.py", "IM-03"), ("plugins/p/src/flat.py", "IM-01")]


@pytest.mark.req("SO-05")
def test_an_unreadable_module_is_a_finding_not_a_crash(tmp_path: Path) -> None:
    _plugin(tmp_path)
    (tmp_path / "plugins/p/src/pkg_p/gone.py").symlink_to(tmp_path / "missing.py")
    assert ("plugins/p/src/pkg_p/gone.py", "IM-06") in _codes(tmp_path)


@pytest.mark.req("SO-05")
def test_main_prints_findings_and_reads_the_exempt_setting(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _plugin(tmp_path, body="import yaml\n")
    assert lint_imports.main(["--root", str(tmp_path)]) == 1
    assert "plugins/p/src/pkg_p/mod.py:1: IM-01 imports 'yaml'" in capsys.readouterr().out
    _write(tmp_path, "devkit.toml", '[lints]\nimports_exempt = ["plugins/p/src/pkg_p/mod.py"]\n')
    assert lint_imports.main(["--root", str(tmp_path)]) == 0
    _write(tmp_path, "devkit.toml", "[lints]\nimports_exempt = 3\n")
    assert lint_imports.main(["--root", str(tmp_path)]) == 2


@pytest.mark.req("SO-05")
def test_the_repo_itself_is_clean() -> None:
    assert lint_imports.main(["--root", str(REPO)]) == 0
