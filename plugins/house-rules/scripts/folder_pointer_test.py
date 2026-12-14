from __future__ import annotations

import json
import tempfile
from pathlib import Path

import folder_pointer as fp
import pytest

import hook_cases as hc
from hook_cases import ROOT, Case, Result, edit_call, fails, stays_silent, write_call
from hook_io import HookError

pytestmark = pytest.mark.req("CS-11")

HOOK = Path(__file__).with_name("folder_pointer.py")
AGENTS = (
    '---\ndescription: "Rules of the alpha feature."\ntags: [agents, alpha]\ntimestamp: 2026-12-01T10:00:00Z\n---\n'
)
FILES = {"devkit.toml": '[context]\n[structure]\nroots = ["src"]\n', "src/alpha/AGENTS.md": AGENTS}
ENV = {"CLAUDE_PROJECT_DIR": ROOT, "TMPDIR": ROOT}
LINE = "Folder rules for this edit: src/alpha/AGENTS.md. Rules of the alpha feature."


def informs(context: str) -> Result:
    body = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": context}}
    return Result(0, body, verb="informs")


CASES = [
    Case(
        "informs on the first edit in a feature folder",
        edit_call(f"{ROOT}/src/alpha/one.py"),
        informs(LINE),
        ENV,
        FILES,
    ),
    Case("informs on a Write of a new file", write_call(f"{ROOT}/src/alpha/new/two.py"), informs(LINE), ENV, FILES),
    Case(
        "stays silent without a [context] table",
        edit_call(f"{ROOT}/src/alpha/one.py"),
        stays_silent(),
        ENV,
        {**FILES, "devkit.toml": '[structure]\nroots = ["src"]\n'},
    ),
    Case("stays silent outside a feature folder", edit_call(f"{ROOT}/docs/a.md"), stays_silent(), ENV, FILES),
    Case("stays silent on a file at the feature root", edit_call(f"{ROOT}/src/a.py"), stays_silent(), ENV, FILES),
    Case(
        "stays silent for a Read",
        hc.tool_call("Read", file_path=f"{ROOT}/src/alpha/one.py"),
        stays_silent(),
        ENV,
        FILES,
    ),
    Case(
        "stays silent without the project variable", edit_call(f"{ROOT}/src/alpha/one.py"), stays_silent(), files=FILES
    ),
    Case(
        "stays silent when the folder has no AGENTS.md",
        edit_call(f"{ROOT}/src/beta/one.py"),
        stays_silent(),
        ENV,
        {**FILES, "src/beta/x.py": ""},
    ),
    Case(
        "fails open on a bad devkit.toml",
        edit_call(f"{ROOT}/src/alpha/one.py"),
        fails("folder_pointer: bad-config: devkit.toml cannot be read (TOMLDecodeError). Fix devkit.toml.\n"),
        ENV,
        {**FILES, "devkit.toml": "[context\n"},
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_folder_pointer(case: Case) -> None:
    assert hc.check(HOOK, case) == case.then


def test_the_line_comes_one_time_for_each_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))
    for name, text in {**FILES, "src/beta/AGENTS.md": AGENTS.replace("alpha", "beta")}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    env = {"CLAUDE_PROJECT_DIR": str(tmp_path)}

    def call(path: str, session: str = "s1") -> str:
        event = edit_call(str(tmp_path / path)) | {"session_id": session, "cwd": str(tmp_path)}
        return fp.answer(json.dumps(event), env).context

    assert call("src/alpha/one.py") == LINE
    assert call("src/alpha/two.py") == ""
    assert call("src/beta/one.py").startswith("Folder rules for this edit: src/beta/AGENTS.md.")
    assert call("src/alpha/one.py", session="s2") == LINE


def test_bad_roots_and_a_block_without_description(tmp_path: Path) -> None:
    with pytest.raises(HookError):
        fp.feature_roots({"structure": {"roots": "src"}})
    assert fp.feature_roots({"structure": {"roots": ["src", "../x", "/abs"]}}) == ("src",)
    assert fp.feature_roots({}) == ("src",)
    (tmp_path / "AGENTS.md").write_text("# no block\n", encoding="utf-8")
    assert fp.description(tmp_path / "AGENTS.md") == ""
    assert fp.description(tmp_path / "missing.md") == ""
    assert fp.first_time(tmp_path / "AGENTS.md" / "x", "a") is False


def test_the_hook_runs_in_ten_seconds_and_is_registered_before_edits() -> None:
    assert hc.RUN_SECONDS == 10
    hc.check(HOOK, CASES[0])
    hooks = json.loads((HOOK.parents[1] / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    command = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/folder_pointer.py"'
    found = [(e["matcher"], h) for e in hooks["PreToolUse"] for h in e["hooks"] if h["command"] == command]
    assert [m for m, _ in found] == ["Write|Edit|MultiEdit"]
    assert found[0][1]["timeout"] <= 10


def test_the_silent_paths_in_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))
    env = {"CLAUDE_PROJECT_DIR": str(tmp_path)}

    def call(event: dict[str, object], environ: dict[str, str] = env) -> str:
        return fp.answer(json.dumps(event | {"cwd": str(tmp_path)}), environ).context

    edit = edit_call(str(tmp_path / "src/alpha/one.py"))
    assert call(edit) == ""
    (tmp_path / "devkit.toml").write_text("[context]\n", encoding="utf-8")
    assert call(edit) == ""
    assert call(edit_call("/elsewhere/src/alpha/one.py")) == ""
    assert call(edit_call("src/alpha/one.py")) == ""
    assert call(hc.tool_call("Read", file_path=str(tmp_path / "src/alpha/one.py"))) == ""
    assert call(edit, {}) == ""
    (tmp_path / "src/alpha").mkdir(parents=True)
    (tmp_path / "src/alpha/AGENTS.md").write_text("# alpha\n", encoding="utf-8")
    assert call(edit) == "Folder rules for this edit: src/alpha/AGENTS.md."
    (tmp_path / "devkit.toml").write_text("[context\n", encoding="utf-8")
    with pytest.raises(HookError):
        call(edit)


def test_the_state_folder_is_private_and_a_link_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os
    import stat

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    state = fp.state_file("s1", tmp_path)
    assert state.parent.name == f"{fp.STATE_DIR}-{os.getuid()}"
    assert stat.S_IMODE(state.parent.stat().st_mode) == 0o700
    (tmp_path / "target.txt").write_text("", encoding="utf-8")
    state.symlink_to(tmp_path / "target.txt")
    assert fp.first_time(state, "src/alpha/AGENTS.md") is False
    assert (tmp_path / "target.txt").read_text(encoding="utf-8") == ""


def test_an_open_state_folder_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    shared = tmp_path / f"{fp.STATE_DIR}-{os.getuid()}"
    shared.mkdir(mode=0o777)
    shared.chmod(0o777)
    with pytest.raises(OSError):
        fp.state_file("s1", tmp_path)


def test_no_session_id_gives_no_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))
    for name, text in FILES.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    event = edit_call(str(tmp_path / "src/alpha/one.py")) | {"session_id": "", "cwd": str(tmp_path)}
    assert fp.answer(json.dumps(event), {"CLAUDE_PROJECT_DIR": str(tmp_path)}).context == ""
