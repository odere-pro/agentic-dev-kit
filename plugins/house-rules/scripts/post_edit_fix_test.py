"""Spec of post_edit_fix.py: which edits it fixes and formats, what it leaves alone, how it fails."""

from __future__ import annotations

from pathlib import Path

import pytest

import hook_cases as hc
from hook_cases import ROOT, Case, edit_call, fails, stays_silent, write_call

pytestmark = pytest.mark.req("HR-HOOK-FIX")

HOOK = Path(__file__).with_name("post_edit_fix.py")
ON = {"devkit.toml": "[hooks]\npython_fix = true\n"}
PROJECT = {"CLAUDE_PROJECT_DIR": ROOT}
RUFF = hc.venv_link("ruff")
MESSY = "import os, sys\nx=1\nprint(sys.argv, os.name)\n"
TIDY = "import os\nimport sys\n\nx = 1\nprint(sys.argv, os.name)\n"


def write(path: str = "a.py") -> dict[str, object]:
    return write_call(f"{ROOT}/{path}", event="PostToolUse")


def failure(code: str, detail: str, fix: str = "Report it to the hook's owner") -> str:
    return f"post_edit_fix: {code}: {detail}. {fix}.\n"


CASES = [
    Case(
        "stays silent after it formats a Write",
        write(),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": MESSY},
        links=RUFF,
        after={"a.py": TIDY},
    ),
    Case(
        "stays silent after it formats an Edit in a sub folder",
        edit_call(f"{ROOT}/src/a.py", event="PostToolUse"),
        stays_silent(),
        env=PROJECT,
        files={**ON, "src/a.py": MESSY},
        links=RUFF,
        after={"src/a.py": TIDY},
    ),
    Case(
        "stays silent and keeps an unused import for the next edit",
        write(),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": "import os\nx=1\n"},
        links=RUFF,
        after={"a.py": "import os\n\nx = 1\n"},
    ),
    Case(
        "stays silent and leaves the file alone when python_fix is off",
        write(),
        stays_silent(),
        env=PROJECT,
        files={"a.py": MESSY},
        links=RUFF,
        after={"a.py": MESSY},
    ),
    Case(
        "stays silent and leaves a file that fix_exclude names alone",
        write("gen/a.py"),
        stays_silent(),
        env=PROJECT,
        files={"devkit.toml": '[hooks]\npython_fix = true\nfix_exclude = ["gen/*"]\n', "gen/a.py": MESSY},
        links=RUFF,
        after={"gen/a.py": MESSY},
    ),
    Case(
        "stays silent and leaves the file alone when the variable is unset",
        write() | {"cwd": ROOT},
        stays_silent(),
        files={**ON, "a.py": MESSY},
        links=RUFF,
        after={"a.py": MESSY},
    ),
    Case(
        "stays silent and leaves the file alone when ruff is only on PATH",
        write(),
        stays_silent(),
        env={**hc.path_with("ruff"), **PROJECT},
        files={**ON, "a.py": MESSY},
        after={"a.py": MESSY},
    ),
    Case(
        "stays silent and leaves the file alone when the session moved out of the project",
        write("project/a.py") | {"cwd": f"{ROOT}/other"},
        stays_silent(),
        env={"CLAUDE_PROJECT_DIR": f"{ROOT}/project"},
        files={"project/devkit.toml": ON["devkit.toml"], "project/a.py": MESSY, "other/keep.txt": ""},
        links={"project/.venv/bin/ruff": RUFF[".venv/bin/ruff"]},
        after={"project/a.py": MESSY},
    ),
    Case(
        "stays silent after it formats without the ruff file above the project",
        write("project/a.py"),
        stays_silent(),
        env={"CLAUDE_PROJECT_DIR": f"{ROOT}/project"},
        files={
            "ruff.toml": 'lint.select = []\nformat.quote-style = "single"\n',
            "project/devkit.toml": ON["devkit.toml"],
            "project/a.py": 'x="a"\n',
        },
        links={"project/.venv/bin/ruff": RUFF[".venv/bin/ruff"]},
        after={"project/a.py": 'x = "a"\n'},
    ),
    Case(
        "stays silent for a symlink that leads out of the project",
        write("project/link.py"),
        stays_silent(),
        env={"CLAUDE_PROJECT_DIR": f"{ROOT}/project"},
        files={"project/devkit.toml": ON["devkit.toml"], "outside/a.py": MESSY},
        links={"project/link.py": f"{ROOT}/outside/a.py", "project/.venv/bin/ruff": RUFF[".venv/bin/ruff"]},
        after={"outside/a.py": MESSY},
    ),
    Case("stays silent for a Markdown file", write("a.md"), stays_silent(), env=PROJECT, files={**ON, "a.md": "x"}),
    Case("stays silent for a Bash call", hc.bash_call("ruff format a.py", "PostToolUse"), stays_silent(), env=PROJECT),
    Case("stays silent when ruff is not installed", write(), stays_silent(), env=PROJECT, files={**ON, "a.py": MESSY}),
    Case("fails open on input that is not JSON", "{", fails(failure("unreadable-input", "stdin is not JSON"))),
    Case(
        "fails open on a relative path",
        write_call("a.py", event="PostToolUse"),
        fails(failure("unreadable-input", "tool_input.file_path is not an absolute path")),
        env=PROJECT,
    ),
    Case(
        "fails open on a hooks table with an unknown key",
        write(),
        fails(failure("bad-config", "devkit.toml [hooks] has an unknown key python_fixx", "Fix devkit.toml")),
        env=PROJECT,
        files={"devkit.toml": "[hooks]\npython_fixx = true\n", "a.py": MESSY},
        links=RUFF,
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_post_edit_fix(case: Case) -> None:
    assert hc.check(HOOK, case) == case.then


def test_the_hook_is_registered_after_edits_with_python3() -> None:
    import json

    hooks = json.loads((HOOK.parents[1] / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    entry = hooks["PostToolUse"][0]
    assert entry["matcher"] == "Write|Edit|MultiEdit"
    assert entry["hooks"][0]["command"] == 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/post_edit_fix.py"'
