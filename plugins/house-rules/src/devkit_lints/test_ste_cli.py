from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from devkit_lints import ste_check, ste_commit, ste_rules

SRC = Path(__file__).resolve().parents[1]
FIXTURES = SRC.parent / "tests" / "fixtures" / "ste"
COMMIT = "add the gate\n\nOpen an issue for the QZX job.\n"


def _standalone(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {"PYTHONPATH": str(SRC), "PATH": os.environ.get("PATH", "")}
    command = [sys.executable, "-S", "-m", "devkit_lints.ste_check", *args]
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)


@pytest.mark.req("HR-15")
def test_checker_runs_outside_the_repo_with_the_standard_library_only(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("Open the ticket. You should close the issue.\n", encoding="utf-8")

    result = _standalone([str(doc), "--vocab", "4"], tmp_path)

    assert result.returncode == 1, result.stderr
    assert "modal-verb" in result.stdout
    assert "do-not-use 'issue'" in result.stdout


@pytest.mark.req("HR-15")
def test_commit_msg_passes_the_vocabulary_and_the_glossary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    message = tmp_path / "msg.txt"
    message.write_text(COMMIT, encoding="utf-8")
    glossary = tmp_path / "glossary.md"
    glossary.write_text("| QZX | A job queue. |\n", encoding="utf-8")

    plain = ste_check.main(["--commit-msg", str(message)])
    kinds_plain = capsys.readouterr().out
    full = ste_check.main(["--commit-msg", str(message), "--vocab", "4", "--glossary", str(glossary)])
    kinds_full = capsys.readouterr().out

    assert (plain, full) == (1, 1)
    assert "undefined-abbreviation" in kinds_plain and "do-not-use" not in kinds_plain
    assert "do-not-use 'issue'" in kinds_full and "undefined-abbreviation" not in kinds_full


@pytest.mark.req("HR-15")
def test_commit_msg_uses_the_given_profile(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    message = tmp_path / "msg.txt"
    message.write_text("add x\n\n" + " ".join(["word"] * 22) + ".\n", encoding="utf-8")

    default = ste_check.main(["--commit-msg", str(message)])
    strict = ste_check.main(["--commit-msg", str(message), "--profile", "error-message"])

    assert (default, strict) == (0, 1)
    assert "sentence-length" in capsys.readouterr().out


@pytest.mark.req("HR-15")
def test_references_resolve_to_the_packaged_copy_when_it_exists(tmp_path: Path) -> None:
    packaged = tmp_path / "ste_references"
    source = tmp_path / "source"

    assert ste_rules.references_dir(packaged, source) == source
    packaged.mkdir()
    assert ste_rules.references_dir(packaged, source) == packaged


@pytest.mark.req("HR-14")
def test_commit_range_json_lists_objects_with_stable_keys(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(ste_commit, "read_log", lambda rng: "\x00abcdef1234\nAdded x\n")

    code = ste_commit.main(["--range", "a..b", "--format", "json"])
    data = json.loads(capsys.readouterr().out)

    assert code == 1
    assert data[0] == {
        "path": "abcdef1",
        "line": 1,
        "rule": "SD-10.7",
        "kind": "subject-mood",
        "detail": data[0]["detail"],
    }


@pytest.mark.req("HR-14")
def test_clean_range_json_is_an_empty_list(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(ste_commit, "read_log", lambda rng: "\x00abcdef1234\nadd x\n")

    assert ste_commit.main(["--range", "a..b", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out) == []


@pytest.mark.req("HR-14")
def test_log_reader_skips_merge_commits(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    ste_commit.read_log("a..b")

    assert "--no-merges" in calls[0]


@pytest.mark.req("HR-14")
def test_git_error_text_reaches_stderr(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def fail(rng: str) -> str:
        raise subprocess.CalledProcessError(128, ["git", "log"], stderr="fatal: bad revision 'x..y'\n")

    monkeypatch.setattr(ste_commit, "read_log", fail)

    assert ste_commit.main(["--range", "x..y"]) == 2
    assert "bad revision 'x..y'" in capsys.readouterr().err


def _project(tmp_path: Path, lints: str, text: str) -> Path:
    (tmp_path / "devkit.toml").write_text(f"[lints]\n{lints}\n", encoding="utf-8")
    doc = tmp_path / "doc.md"
    doc.write_text(text, encoding="utf-8")
    return doc


@pytest.mark.req("HR-15")
def test_checker_reads_the_glossary_of_devkit_toml(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _project(tmp_path, 'ste_glossary = ["QZX"]', "Open the QZX queue.\n")

    with_toml = ste_check.main([str(doc), "--root", str(tmp_path)])
    without = ste_check.main([str(doc), "--root", str(tmp_path / "elsewhere")])

    assert (with_toml, without) == (0, 1)
    assert "undefined-abbreviation 'QZX'" in capsys.readouterr().out


@pytest.mark.req("HR-15")
def test_a_kept_word_is_not_a_do_not_use_finding(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _project(tmp_path, 'ste_keep = ["check"]', "Run the check before a merge.\n")

    kept = ste_check.main([str(doc), "--vocab", "8", "--root", str(tmp_path)])
    kept_out = capsys.readouterr().out
    plain = ste_check.main([str(doc), "--vocab", "8", "--root", str(tmp_path / "elsewhere")])

    assert (kept, kept_out) == (0, "")
    assert plain == 1
    assert "do-not-use 'check'" in capsys.readouterr().out


@pytest.mark.req("HR-15")
@pytest.mark.parametrize("lints", ["ste_keep = 3", 'ste_keep = [""]', "ste_glossary = 3"])
def test_a_bad_project_term_list_exits_2(tmp_path: Path, lints: str, capsys: pytest.CaptureFixture[str]) -> None:
    doc = _project(tmp_path, lints, "Run the check.\n")

    assert ste_check.main([str(doc), "--root", str(tmp_path)]) == 2
    assert "ste_" in capsys.readouterr().err
