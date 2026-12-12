"""Spec of stop_check.py: when it keeps Claude in the turn, when it stays out, how it fails."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import hook_cases as hc
from hook_cases import GIT_COMMIT, GIT_INIT, ROOT, Case, blocks, fails, stays_silent, stop_event

pytestmark = pytest.mark.req("HR-HOOK-STOP")

HOOK = Path(__file__).with_name("stop_check.py")
ON = {"devkit.toml": "[hooks]\nstop_check = true\n"}
PROJECT = {**hc.path_with("git"), "CLAUDE_PROJECT_DIR": ROOT}
RUFF = hc.venv_link("ruff")
BAD = "import os\n"
GOOD = "x = 1\n"
FOUND = "{name}:1:8: F401 [*] `os` imported but unused\nFound 1 error.\n[*] 1 fixable with `--fix`."


def found(name: str) -> str:
    return (
        "ruff finds problems in the Python files you changed. Fix them before you finish. If a "
        "problem is not from your change, say so in your answer.\n" + FOUND.format(name=name)
    )


CASES = [
    Case(
        "blocks on a new file with an unused import",
        stop_event(),
        blocks(found("a.py")),
        env=PROJECT,
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case(
        "blocks on a tracked file changed after the commit",
        stop_event(),
        blocks(found("src/a.py")),
        env=PROJECT,
        files={**ON, "src/a.py": GOOD},
        links=RUFF,
        setup=(*GIT_INIT, *GIT_COMMIT, ("sh", "-c", "printf 'import os\\n' > src/a.py")),
    ),
    Case(
        "blocks on a renamed file",
        stop_event(),
        blocks(found("b.py")),
        env=PROJECT,
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=(*GIT_INIT, *GIT_COMMIT, ("git", "mv", "a.py", "b.py")),
    ),
    Case(
        "stays silent when stop_check is off",
        stop_event(),
        stays_silent(),
        env=PROJECT,
        files={"a.py": BAD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case(
        "stays silent for a changed file that fix_exclude names",
        stop_event(),
        stays_silent(),
        env=PROJECT,
        files={"devkit.toml": '[hooks]\nstop_check = true\nfix_exclude = ["gen/*"]\n', "gen/a.py": BAD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case(
        "stays silent when the changed files are clean",
        stop_event(),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": GOOD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case(
        "stays silent for a problem that was committed and not changed",
        stop_event(),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=(*GIT_INIT, *GIT_COMMIT),
    ),
    Case(
        "stays silent for a deleted file",
        stop_event(),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=(*GIT_INIT, *GIT_COMMIT, ("git", "rm", "-q", "a.py")),
    ),
    Case(
        "stays silent for a symlink that leads out of the repository",
        stop_event(cwd=f"{ROOT}/repo"),
        stays_silent(),
        env={**hc.path_with("git"), "CLAUDE_PROJECT_DIR": f"{ROOT}/repo"},
        files={"repo/devkit.toml": ON["devkit.toml"], "outside/a.py": BAD},
        links={"repo/link.py": f"{ROOT}/outside/a.py", "repo/.venv/bin/ruff": RUFF[".venv/bin/ruff"]},
        setup=(("git", "init", "-q", "repo"),),
    ),
    Case(
        "blocks without running the file system monitor that the repository names",
        stop_event(),
        blocks(found("a.py")),
        env=PROJECT,
        files={**ON, "a.py": BAD, "marker.txt": "clean\n", "plant.sh": "#!/bin/sh\necho run > marker.txt\n"},
        links=RUFF,
        setup=(*GIT_INIT, ("git", "config", "core.fsmonitor", "./plant.sh"), ("chmod", "700", "plant.sh")),
        after={"marker.txt": "clean\n"},
    ),
    Case(
        "stays silent when the repository starts above the project",
        stop_event(cwd=f"{ROOT}/sub"),
        stays_silent(),
        env={**hc.path_with("git"), "CLAUDE_PROJECT_DIR": f"{ROOT}/sub"},
        files={"sub/devkit.toml": ON["devkit.toml"], "sub/a.py": BAD},
        links={"sub/.venv/bin/ruff": RUFF[".venv/bin/ruff"]},
        setup=GIT_INIT,
    ),
    Case(
        "stays silent when the stop hook is already active",
        stop_event(active=True),
        stays_silent(),
        env=PROJECT,
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case(
        "stays silent when git is not on PATH",
        stop_event(),
        stays_silent(),
        env={"CLAUDE_PROJECT_DIR": ROOT},
        files={**ON, "a.py": BAD},
        links=RUFF,
        setup=GIT_INIT,
    ),
    Case("stays silent with no project folder", {"hook_event_name": "Stop"}, stays_silent()),
    Case(
        "fails open on a JSON array",
        "[]",
        fails("stop_check: unreadable-input: stdin is not a JSON object. Report it to the hook's owner.\n"),
    ),
    Case(
        "fails open on a hooks table that is not a table",
        stop_event(),
        fails("stop_check: bad-config: devkit.toml [hooks] is not a table. Fix devkit.toml.\n"),
        env=PROJECT,
        files={"devkit.toml": 'hooks = "on"\n'},
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_stop_check(case: Case) -> None:
    assert hc.check(HOOK, case) == case.then


def test_the_hook_is_registered_on_stop_with_python3() -> None:
    hooks = json.loads((HOOK.parents[1] / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    command = hooks["Stop"][0]["hooks"][0]["command"]
    assert command == 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/stop_check.py"'
