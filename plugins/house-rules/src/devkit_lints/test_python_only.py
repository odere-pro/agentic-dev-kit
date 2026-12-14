from __future__ import annotations

import ast
from pathlib import Path

import pytest

from devkit_lints import lint_imports, python_only

pytestmark = pytest.mark.req("SO-05")
REPO = Path(__file__).resolve().parents[4]


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _codes(root: Path, **kwargs: frozenset[str]) -> list[tuple[str, str]]:
    return [(f.rel, f.code) for f in lint_imports.scan(root, **kwargs)]


def _plugin(root: Path, body: str = "import json\n") -> None:
    _write(root, "plugins/p/src/pkg_p/mod.py", body)
    _write(root, "plugins/p/src/pkg_p/test_mod.py", "from pkg_p import mod\n")


@pytest.mark.parametrize("name", ["run.sh", "a.bash", "b.zsh", "c.ps1", "d.bat", "e.cmd"])
def test_a_shell_file_under_plugins_is_im08(tmp_path: Path, name: str) -> None:
    _plugin(tmp_path)
    _write(tmp_path, f"plugins/p/scripts/{name}", "echo hi\n")
    assert _codes(tmp_path) == [(f"plugins/p/scripts/{name}", "IM-08")]


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("#!/bin/bash\n", True),
        ("#!/usr/bin/env node\n", True),
        ("#!/usr/bin/env python\n", True),
        ("#!/usr/bin/env python3\n", False),
        ("#!/usr/bin/python3 -I\n", False),
        ("#!/usr/bin/env -S python3 -I\n", False),
        ("print(1)\n", False),
    ],
)
def test_only_a_python3_shebang_passes(tmp_path: Path, line: str, found: bool) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/scripts/tool", line + "x\n")
    assert _codes(tmp_path) == ([("plugins/p/scripts/tool", "IM-08")] if found else [])


def test_fixtures_and_ignored_folders_may_hold_shell_files(tmp_path: Path) -> None:
    _plugin(tmp_path)
    for rel in ("tests/fixtures/a.sh", "evals/case/fixture/b.sh", "node_modules/c.sh", "out/d.sh"):
        _write(tmp_path, f"plugins/p/{rel}", "#!/bin/sh\n")
    (tmp_path / "plugins/p/scripts").mkdir(parents=True)
    (tmp_path / "plugins/p/scripts/blob.bin").write_bytes(b"\xff\xfe#!")
    assert _codes(tmp_path) == []


@pytest.mark.parametrize(
    "body",
    [
        "import os\nos.system('ls')\n",
        "import os\nos.popen('ls')\n",
        "from os import system\nsystem('ls')\n",
        "import subprocess\nsubprocess.run('ls', shell=True)\n",
        "import subprocess\nsubprocess.check_output(['bash', 'x.sh'])\n",
        "import subprocess\nsubprocess.Popen(('/bin/sh', '-c', 'ls'))\n",
        "import subprocess\nsubprocess.call(['zsh'])\n",
        "import subprocess\nsubprocess.getoutput('ls')\n",
        "from subprocess import run\nrun(['sh', '-c', 'ls'])\n",
    ],
)
def test_a_shell_call_in_plugin_code_is_im09(tmp_path: Path, body: str) -> None:
    _plugin(tmp_path, body)
    assert _codes(tmp_path) == [("plugins/p/src/pkg_p/mod.py", "IM-09")]


@pytest.mark.parametrize(
    "body",
    [
        "import subprocess\nsubprocess.run(['git', 'status'], check=False)\n",
        "import subprocess, sys\nsubprocess.run([sys.executable, '-I', 'x.py'], shell=False)\n",
        "import subprocess\ncmd = ['git']\nsubprocess.run(cmd)\n",
    ],
)
def test_a_direct_program_call_passes(tmp_path: Path, body: str) -> None:
    _plugin(tmp_path, body)
    assert _codes(tmp_path) == []


def test_a_test_may_call_a_shell_and_an_exempt_path_is_skipped(tmp_path: Path) -> None:
    _plugin(tmp_path, "import os\nos.system('ls')\n")
    _write(tmp_path, "plugins/p/src/pkg_p/test_more.py", "import subprocess\nsubprocess.run(['bash', 'x'])\n")
    _write(tmp_path, "plugins/p/scripts/run.sh", "echo\n")
    exempt = frozenset({"plugins/p/src/pkg_p/mod.py", "plugins/p/scripts/run.sh"})
    assert _codes(tmp_path, shell_exempt=exempt) == []


def test_a_scaffold_with_a_third_party_import_is_im10(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/evals/case/scaffold.py", "import shutil\nimport yaml\nimport pkg_p\nimport pkg_q\n")
    _write(tmp_path, "plugins/q/src/pkg_q/__init__.py", "")
    _write(tmp_path, "plugins/p/evals/case/fixture/app.py", "import requests\n")
    _write(tmp_path, "plugins/p/tests/test_x.py", "import pytest\n")
    found = [(f.rel, f.code, f.detail) for f in lint_imports.scan(tmp_path)]
    assert found == [
        (
            "plugins/p/evals/case/scaffold.py",
            "IM-10",
            "imports 'yaml', which is not in the standard library or this plugin",
        ),
        (
            "plugins/p/evals/case/scaffold.py",
            "IM-10",
            "imports 'pkg_q', which is not in the standard library or this plugin",
        ),
    ]


def test_a_scaffold_that_does_not_parse_is_im06(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/evals/case/scaffold.py", "def (\n")
    assert _codes(tmp_path) == [("plugins/p/evals/case/scaffold.py", "IM-06")]


@pytest.mark.parametrize(
    ("form", "found"),
    [
        ("Bash(python3 -m devkit_x*)", False),
        ("Bash(PYTHONPATH=* python3 -m devkit_x*)", False),
        ("Bash(uv run python -m devkit_x*)", False),
        ("Bash(make check*)", False),
        ("Bash(git status*)", False),
        ("Bash(git log*)", False),
        ("Bash(git commit -m*)", True),
        ("Bash(npm test*)", True),
        ("Bash(bash x.sh)", True),
        ("Bash(makefoo)", True),
    ],
)
def test_a_bash_form_outside_the_list_is_im11(tmp_path: Path, form: str, found: bool) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/skills/s/SKILL.md", f"---\nname: s\nallowed-tools: Read, {form}\n---\n\n# s\n")
    _write(tmp_path, "plugins/p/agents/a.md", f"---\nname: a\ntools: [Read, {form}]\n---\n\nText.\n")
    expected = [("plugins/p/agents/a.md", "IM-11"), ("plugins/p/skills/s/SKILL.md", "IM-11")]
    assert _codes(tmp_path) == (expected if found else [])


def test_an_exempt_bash_form_passes(tmp_path: Path) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/skills/s/SKILL.md", "---\nname: s\nallowed-tools: Bash(git commit -m*)\n---\n")
    assert _codes(tmp_path, bash_exempt=frozenset({"git commit -m*"})) == []


def test_the_shell_call_finder_names_the_call() -> None:
    tree = ast.parse("import os\nos.system('x')\n")
    assert python_only.shell_calls(tree) == [(2, "os.system")]


def test_lint_imports_reads_the_exempt_lists_from_devkit_toml(tmp_path: Path) -> None:
    _plugin(tmp_path, "import os\nos.system('ls')\n")
    _write(tmp_path, "devkit.toml", '[lints]\nshell_exempt = ["plugins/p/src/pkg_p/mod.py"]\n')
    assert lint_imports.main(["--root", str(tmp_path)]) == 0
    _write(tmp_path, "devkit.toml", "[lints]\nshell_exempt = 3\n")
    assert lint_imports.main(["--root", str(tmp_path)]) == 2


def test_the_real_repo_follows_the_python_only_rule() -> None:
    assert lint_imports.main(["--root", str(REPO)]) == 0


@pytest.mark.parametrize(
    "rel", ["plugins/p/scripts_probe.py", "plugins/p/evals/case/scaffold.py", "plugins/p/hooks/x.py"]
)
def test_a_shell_call_outside_src_and_scripts_is_im09(tmp_path: Path, rel: str) -> None:
    _plugin(tmp_path)
    _write(tmp_path, rel, "import os\nos.system('ls')\n")
    _write(tmp_path, "plugins/p/evals/case/fixture/app.py", "import os\nos.system('ls')\n")
    _write(tmp_path, "plugins/p/tests/test_y.py", "import os\nos.system('ls')\n")
    assert _codes(tmp_path) == [(rel, "IM-09")]


GUARD = """RESTRICTED_AGENTS = frozenset({"a", "b"})\n"""
HOOKS = (
    '{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": '
    '[{"type": "command", "command": "python3 \\"${CLAUDE_PLUGIN_ROOT}/scripts/guard.py\\""}]}]}}'
)


def _agent(root: Path, name: str, tools: str) -> None:
    _write(root, f"plugins/p/agents/{name}.md", f"---\nname: {name}\ntools: {tools}\n---\n\nText.\n")


@pytest.mark.parametrize("tools", ["Read, Bash", "[Read, Bash]", "Bash"])
def test_bare_bash_in_a_skill_is_im11(tmp_path: Path, tools: str) -> None:
    _plugin(tmp_path)
    _write(tmp_path, "plugins/p/skills/s/SKILL.md", f"---\nname: s\nallowed-tools: {tools}\n---\n\n# s\n")
    found = lint_imports.scan(tmp_path)
    assert [(f.rel, f.code) for f in found] == [("plugins/p/skills/s/SKILL.md", "IM-11")]
    assert "bare Bash" in found[0].detail


def test_bare_bash_in_an_agent_passes_only_when_the_bash_guard_lists_it(tmp_path: Path) -> None:
    _plugin(tmp_path)
    for name in ("a", "c"):
        _agent(tmp_path, name, "Read, Grep, Bash")
    _agent(tmp_path, "d", "Read, Bash(make *)")
    assert _codes(tmp_path) == [("plugins/p/agents/a.md", "IM-11"), ("plugins/p/agents/c.md", "IM-11")]
    _write(tmp_path, "plugins/p/scripts/guard.py", GUARD)
    _write(tmp_path, "plugins/p/scripts/test_guard.py", "import guard\n")
    assert ("plugins/p/agents/a.md", "IM-11") in _codes(tmp_path)
    _write(tmp_path, "plugins/p/hooks/hooks.json", HOOKS)
    assert [c for c in _codes(tmp_path) if c[1] == "IM-11"] == [("plugins/p/agents/c.md", "IM-11")]


@pytest.mark.parametrize(
    "hooks",
    [
        HOOKS.replace("PreToolUse", "PostToolUse"),
        HOOKS.replace('"Bash"', '"Write"'),
        HOOKS.replace("guard.py", "other.py"),
        "not json",
    ],
)
def test_a_guard_that_does_not_run_before_bash_covers_no_agent(tmp_path: Path, hooks: str) -> None:
    _plugin(tmp_path)
    _agent(tmp_path, "a", "Read, Bash")
    _write(tmp_path, "plugins/p/scripts/guard.py", GUARD)
    _write(tmp_path, "plugins/p/scripts/test_guard.py", "import guard\n")
    _write(tmp_path, "plugins/p/hooks/hooks.json", hooks)
    assert ("plugins/p/agents/a.md", "IM-11") in _codes(tmp_path)


def test_each_agent_with_bare_bash_in_this_repo_has_a_guard() -> None:
    assert [h for h in python_only.bare_bash_hits(REPO)] == []
