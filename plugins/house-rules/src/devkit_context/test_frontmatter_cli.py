from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_context.__main__ import main

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "frontmatter" / "good"
CLOCK = datetime(2026, 12, 8, 15, 23, 51, tzinfo=UTC)
MARKER = "ZEBRAWORD"


class FakeGit:
    def __init__(self, files: dict[str, str] | None = None, first: datetime | None = None) -> None:
        self.files = files or {}
        self.first = first

    def show(self, ref: str, rel: str) -> str | None:
        return self.files.get(rel)

    def first_time(self, rel: str) -> datetime | None:
        return self.first

    def has_ref(self, ref: str) -> bool:
        return True


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    shutil.copytree(GOOD, tmp_path / "good")
    root = tmp_path / "good"
    (root / "docs" / "new.md").write_text(f"# New\n\n{MARKER}\n")
    return root


def run(root: Path, *argv: str, git: FakeGit | None = None) -> int:
    return main(["--root", str(root), *argv], git=git or FakeGit(), clock=lambda: CLOCK)


@pytest.mark.req("FM-09")
def test_frontmatter_cli_stamp_uses_the_first_commit_time(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    first = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    code = run(
        tree,
        "stamp",
        str(tree / "docs/new.md"),
        "--description",
        "A new page.",
        "--tags",
        "readme, docs",
        git=FakeGit(first=first),
    )
    assert code == 0
    assert capsys.readouterr().out == "stamp: docs/new.md written\n"
    assert (
        (tree / "docs/new.md")
        .read_text()
        .startswith('---\ndescription: "A new page."\ntags: [readme, docs]\ntimestamp: 2026-01-02T03:04:05Z\n---\n\n')
    )


@pytest.mark.req("FM-09")
def test_frontmatter_cli_stamp_json_uses_the_clock_and_prints_no_body(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        run(tree, "--json", "stamp", str(tree / "docs/new.md"), "--description", "A new page.", "--tags", "readme") == 0
    )
    out = capsys.readouterr().out
    assert json.loads(out) == {"schema": 1, "command": "stamp", "path": "docs/new.md", "changed": True, "findings": []}
    assert "timestamp: 2026-12-08T15:23:51Z" in (tree / "docs/new.md").read_text()
    assert MARKER not in out


@pytest.mark.req("FM-09")
def test_frontmatter_cli_stamp_refuses_a_block_and_an_exempt_file(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = (tree / "README.md").read_text()
    assert run(tree, "stamp", str(tree / "README.md"), "--description", "A page.", "--tags", "readme") == 1
    assert run(tree, "stamp", str(tree / "skills/demo/SKILL.md"), "--description", "A page.", "--tags", "readme") == 1
    out = capsys.readouterr().out
    assert "README.md: WR-01" in out
    assert "skills/demo/SKILL.md: WR-03" in out
    assert MARKER not in out
    assert (tree / "README.md").read_text() == before


@pytest.mark.req("FM-09")
def test_frontmatter_cli_bad_input_exits_2(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = str(tree / "docs/new.md")
    assert run(tree, "stamp", doc, "--description", "A page.", "--tags", "readme", "--timestamp", "2026-12-08") == 2
    assert run(tree, "stamp", str(tree / "missing.md"), "--description", "A page.", "--tags", "readme") == 2
    assert run(tree, "restore", str(tree.parent / "outside.md")) == 2
    (tree / "devkit.toml").write_text('[frontmatter]\nkinds = ["adr"]\n')
    assert run(tree, "tags") == 2
    assert "kinds must hold the kind record" in capsys.readouterr().err


@pytest.mark.req("FM-10")
def test_frontmatter_cli_restore_puts_the_block_back(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    readme = tree / "README.md"
    committed = readme.read_text()
    readme.write_text(f"# Fixture\n\n{MARKER} again.\n")
    assert run(tree, "--json", "restore", str(readme), git=FakeGit({"README.md": committed})) == 0
    out = capsys.readouterr().out
    assert json.loads(out)["changed"] is True
    assert readme.read_text().startswith(committed.split("# Fixture")[0])
    assert MARKER not in out
    assert run(tree, "restore", str(tree / "docs/new.md")) == 1
    assert "docs/new.md: WR-02" in capsys.readouterr().out


@pytest.mark.req("FM-11")
def test_frontmatter_cli_tags_counts_each_kind_scope_and_feature(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tree, "tags") == 0
    lines = capsys.readouterr().out.splitlines()
    assert "kind adr 1" in lines
    assert "kind record 0" in lines
    assert "scope docs 2" in lines
    assert "feature alpha 3" in lines
    assert run(tree, "--json", "tags") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema"] == 1
    assert {"group": "kind", "tag": "agents", "files": 1} in payload["tags"]


@pytest.mark.req("FM-11")
def test_frontmatter_cli_takes_root_and_json_after_the_command(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["tags", "--root", str(tree), "--json"], git=FakeGit(), clock=lambda: CLOCK) == 0
    assert json.loads(capsys.readouterr().out)["command"] == "tags"


@pytest.mark.req("FM-10")
def test_frontmatter_cli_restore_on_a_file_with_a_block_reports_no_change(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = (tree / "README.md").read_text()
    assert run(tree, "restore", str(tree / "README.md")) == 0
    assert capsys.readouterr().out == "restore: README.md unchanged\n"
    assert run(tree, "--json", "restore", str(tree / "README.md")) == 0
    assert json.loads(capsys.readouterr().out)["changed"] is False
    assert (tree / "README.md").read_text() == before
