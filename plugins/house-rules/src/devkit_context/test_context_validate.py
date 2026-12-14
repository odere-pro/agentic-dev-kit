from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_context.__main__ import main
from devkit_context.git import Git
from devkit_context.validate import named_files, validate
from devkit_lints.lint_links import split_doc

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "context" / "good"
OLD = datetime(2026, 12, 1, tzinfo=UTC)
NEW = datetime(2026, 12, 9, tzinfo=UTC)


@dataclass(frozen=True)
class FakeTimes:
    times: dict[str, datetime] = field(default_factory=dict)

    def last_time(self, rel: str) -> datetime | None:
        return self.times.get(rel)


def copy(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    shutil.copytree(GOOD, root)
    return root


def run(root: Path, capsys: pytest.CaptureFixture[str], *argv: str, times: FakeTimes | None = None) -> tuple[int, str]:
    code = main([*argv, "--root", str(root)], times=times or FakeTimes())
    return code, capsys.readouterr().out


@pytest.mark.req("CT-06")
def test_validate_fails_a_bad_block_a_broken_link_and_a_missing_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy(tmp_path)
    (root / "docs" / "bad.md").write_text(
        "# Bad\n\nSee [gone](gone.md) and `docs/none.md`. ZEBRAWORD.\n", encoding="utf-8"
    )
    code, out = run(root, capsys, "validate", "docs/bad.md")
    assert code == 1
    assert out.splitlines() == [
        "docs/bad.md: CV-01 FAIL FB-01 no front matter block, or line 1 is not ---",
        "docs/bad.md: CV-02 FAIL line 3: the link 'gone.md' leads to no file",
        "docs/bad.md: CV-03 FAIL line 3: the path 'docs/none.md' does not exist",
        "validate: 1 files, 3 FAIL, 0 WARN",
    ]
    assert "ZEBRAWORD" not in out


@pytest.mark.req("CT-07")
def test_validate_warns_when_a_named_file_is_newer(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    times = FakeTimes({"src/alpha/AGENTS.md": OLD, "src/alpha/one.py": NEW})
    code, out = run(root, capsys, "validate", "src/alpha/AGENTS.md", times=times)
    assert code == 0
    assert out.splitlines()[0] == (
        "src/alpha/AGENTS.md: CV-04 WARN 1 named files have a newer commit than the document: src/alpha/one.py"
    )
    assert run(root, capsys, "validate", "src/alpha/AGENTS.md", "--strict", times=times)[0] == 1


@pytest.mark.req("CT-07")
def test_validate_gives_no_warning_for_a_new_document(tmp_path: Path) -> None:
    root = copy(tmp_path)
    assert validate(root, "src/alpha/AGENTS.md", FakeTimes({"src/alpha/one.py": NEW})) == []
    doc = split_doc((root / "docs/design/alpha.md").read_text(encoding="utf-8").splitlines())
    assert named_files(root, "docs/design/alpha.md", doc) == ["src/alpha/one.py"]


@pytest.mark.req("CT-08")
def test_validate_notes_a_record(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(copy(tmp_path), capsys, "validate", "docs/records/2026-12-01-run.md", "--json")
    payload = json.loads(out)
    assert code == 0 and payload["schema"] == 1
    assert [(f["code"], f["status"]) for f in payload["findings"]] == [("CV-05", "note")]


@pytest.mark.req("CT-09")
def test_validate_of_an_agents_file_runs_the_size_check(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    toml = (root / "devkit.toml").read_text(encoding="utf-8")
    (root / "devkit.toml").write_text(toml + "max_folder_lines = 5\n", encoding="utf-8")
    code, out = run(root, capsys, "validate", "src/alpha/AGENTS.md")
    assert code == 1
    assert out.splitlines()[0] == "src/alpha/AGENTS.md: CV-06 FAIL CX-04 19 lines, more than max_folder_lines 5"


@pytest.mark.req("CT-11")
def test_validate_exits_2_for_a_path_it_cannot_read(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    assert main(["validate", "docs/none.md", "--root", str(root)]) == 2
    assert main(["validate", "../x.md", "--root", str(root)]) == 2
    assert main(["validate", str(tmp_path / "x.md"), "--root", str(root)]) == 2
    assert "is not" in capsys.readouterr().err


@pytest.mark.req("CT-13")
def test_check_runs_the_three_lints(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    assert run(root, capsys, "check") == (0, "check: 0 problems\n")
    (root / "src" / "beta" / "TODO.md").unlink()
    (root / "AGENTS.md").write_text("# Root\n", encoding="utf-8")
    code, out = run(root, capsys, "check", "--json")
    codes = sorted({f["code"] for f in json.loads(out)["findings"]})
    assert code == 1 and codes == ["CX-01", "FB-01", "FS-03"]


@pytest.mark.req("CT-07")
def test_git_gives_the_last_commit_time(tmp_path: Path) -> None:
    when = "2026-12-08T15:23:51Z"
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    ident = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]
    (tmp_path / "doc.md").write_text("one\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "one"]):
        subprocess.run(["git", "-C", str(tmp_path), *ident, *args], check=True, capture_output=True, env=env)
    assert Git(tmp_path).last_time("doc.md") == datetime(2026, 12, 8, 15, 23, 51, tzinfo=UTC)
    assert Git(tmp_path).last_time("new.md") is None


@pytest.mark.req("CT-07")
def test_a_folder_doc_that_names_its_own_file_gives_no_stale_warning(tmp_path: Path) -> None:
    root = copy(tmp_path)
    doc = root / "src" / "alpha" / "AGENTS.md"
    doc.write_text(doc.read_text(encoding="utf-8") + "\nSee `AGENTS.md` and `TODO.md`.\n", encoding="utf-8")
    times = FakeTimes({"src/alpha/AGENTS.md": OLD, "AGENTS.md": NEW, "TODO.md": NEW})
    assert validate(root, "src/alpha/AGENTS.md", times) == []


@pytest.mark.req("CT-11")
def test_an_unreadable_file_or_a_missing_root_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    (root / "docs" / "gone.md").symlink_to(root / "docs" / "nothing.md")
    for argv in (["find"], ["for", "src/alpha/one.py"], ["check"]):
        assert main([*argv, "--root", str(root)]) == 2
    assert main(["find", "--root", str(tmp_path / "missing")]) == 2
    assert "cannot be read" in capsys.readouterr().err


@pytest.mark.req("CT-09")
def test_validate_of_an_agents_file_checks_the_file_table(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy(tmp_path)
    (root / "src/alpha/extra.py").write_text("X = 1\n", encoding="utf-8")
    assert run(root, capsys, "validate", "src/alpha/AGENTS.md")[0] == 0
    toml = root / "devkit.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace('tests = "off"', 'tests = "off"\nfile_table = true'))
    code, out = run(root, capsys, "validate", "src/alpha/AGENTS.md")
    assert code == 1
    assert "src/alpha/AGENTS.md: CV-06 FAIL FS-08 extra.py has no row in the file table" in out
    assert run(root, capsys, "validate", "docs/design/alpha.md")[0] == 0
