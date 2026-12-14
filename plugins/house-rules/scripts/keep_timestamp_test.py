from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

import hook_cases as hc
from hook_cases import ROOT, Case, denies, fails, stays_silent, tool_call, write_call

pytestmark = pytest.mark.req("HR-HOOK-STAMP")

HOOK = Path(__file__).with_name("keep_timestamp.py")
PROJECT = {"CLAUDE_PROJECT_DIR": ROOT}
REASON = "the front matter timestamp is the creation time; do not change it"
OLD = "timestamp: 2026-11-03T08:15:00Z"
NEW = "timestamp: 2026-12-14T10:00:00Z"
GUIDE = f'---\ndescription: "A guide."\ntags: [guide]\n{OLD}\n---\n\n# Guide\n\nText.\n'
PLAIN = "# Guide\n\nText.\n"


def edit(path: str, old: str, new: str, **extra: Any) -> dict[str, object]:
    return tool_call("Edit", file_path=f"{ROOT}/{path}", old_string=old, new_string=new, **extra)


def multi(path: str, *pairs: tuple[str, str]) -> dict[str, object]:
    edits = [{"old_string": old, "new_string": new} for old, new in pairs]
    return tool_call("MultiEdit", file_path=f"{ROOT}/{path}", edits=edits)


CASES = [
    Case(
        "denies an Edit that changes the timestamp",
        edit("docs/guide.md", OLD, NEW),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "denies an Edit that deletes the timestamp line",
        edit("docs/guide.md", f"{OLD}\n", ""),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "denies a MultiEdit whose second edit changes the timestamp",
        multi("docs/guide.md", ("Text.", "More text."), (OLD, NEW)),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "denies a Write that gives the file a new timestamp",
        write_call(f"{ROOT}/docs/guide.md", GUIDE.replace(OLD, NEW)),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "denies a Write that drops the front matter block",
        write_call(f"{ROOT}/docs/guide.md", PLAIN),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "denies an Edit without a project folder",
        edit("docs/guide.md", OLD, NEW),
        denies(REASON),
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent for an Edit of the body",
        edit("docs/guide.md", "Text.", "More text."),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent for an Edit of the description",
        edit("docs/guide.md", "A guide.", "The guide."),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent for a Write that keeps the timestamp",
        write_call(f"{ROOT}/docs/guide.md", GUIDE.replace("Text.", "New text.")),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent for a Write of a new file",
        write_call(f"{ROOT}/docs/new.md", GUIDE.replace(OLD, NEW)),
        stays_silent(),
        env=PROJECT,
    ),
    Case(
        "stays silent for a file without a block",
        edit("docs/plain.md", "Text.", NEW),
        stays_silent(),
        env=PROJECT,
        files={"docs/plain.md": PLAIN},
    ),
    Case(
        "stays silent for an exempt skill file",
        edit("skills/a/SKILL.md", OLD, NEW),
        stays_silent(),
        env=PROJECT,
        files={"skills/a/SKILL.md": GUIDE},
    ),
    Case(
        "stays silent for a file in the exempt list of devkit.toml",
        edit("docs/guide.md", OLD, NEW),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE, "devkit.toml": '[frontmatter]\nexempt = ["docs/*.md"]\n'},
    ),
    Case(
        "stays silent for a file that is not Markdown",
        edit("notes.txt", OLD, NEW),
        stays_silent(),
        env=PROJECT,
        files={"notes.txt": GUIDE},
    ),
    Case(
        "stays silent for an Edit whose old text is not in the file",
        edit("docs/guide.md", "absent", NEW),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent for another tool",
        tool_call("Read", file_path=f"{ROOT}/docs/guide.md"),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "stays silent when replace_all keeps the timestamp",
        edit("docs/guide.md", "Text.", "Other.", replace_all=True),
        stays_silent(),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    ),
    Case(
        "fails open on input that is not JSON",
        "not json",
        fails("keep_timestamp: unreadable-input: stdin is not JSON. Report it to the hook's owner.\n"),
    ),
    Case(
        "fails open on a devkit.toml that does not parse",
        edit("docs/guide.md", OLD, NEW),
        fails("keep_timestamp: bad-config: devkit.toml cannot be read (TOMLDecodeError). Fix devkit.toml.\n"),
        env=PROJECT,
        files={"docs/guide.md": GUIDE, "devkit.toml": "[frontmatter\n"},
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_keep_timestamp(case: Case) -> None:
    assert hc.check(HOOK, case) == case.then


def _cpu_of_children() -> float:
    times = os.times()
    return times.children_user + times.children_system


def test_the_hook_uses_less_than_one_second_of_cpu() -> None:
    case = Case(
        "denies a timed Edit",
        edit("docs/guide.md", OLD, NEW),
        denies(REASON),
        env=PROJECT,
        files={"docs/guide.md": GUIDE},
    )
    start = _cpu_of_children()
    assert hc.check(HOOK, case) == case.then
    assert _cpu_of_children() - start < 1.0


def test_the_hook_is_registered_before_each_edit() -> None:
    hooks = json.loads(HOOK.parents[1].joinpath("hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    commands = [
        h["command"]
        for entry in hooks["PreToolUse"]
        if entry["matcher"] == "Write|Edit|MultiEdit"
        for h in entry["hooks"]
    ]
    assert commands.count('python3 "${CLAUDE_PLUGIN_ROOT}/scripts/keep_timestamp.py"') == 1
    assert commands[0] == 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/keep_timestamp.py"'
