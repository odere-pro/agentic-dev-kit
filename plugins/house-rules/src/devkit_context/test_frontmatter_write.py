from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_context.block import BlockRules
from devkit_context.write import restore, stamp

RULES = BlockRules(kinds=frozenset({"adr", "readme"}), scopes=frozenset({"docs"}), path="doc.md")
CLOCK = datetime(2026, 12, 8, 15, 23, 51, tzinfo=UTC)
BLOCK = '---\ndescription: "One store."\ntags: [adr, docs]\ntimestamp: 2026-12-08T15:23:51Z\n---\n'


class FakeGit:
    def __init__(self, files: dict[str, str]) -> None:
        self.files = files

    def show(self, ref: str, rel: str) -> str | None:
        return self.files.get(rel)

    def first_time(self, rel: str) -> datetime | None:
        return None

    def has_ref(self, ref: str) -> bool:
        return True


@pytest.mark.req("FM-09")
def test_frontmatter_stamp_adds_a_block_with_the_clock_time(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("\n\n# ADR\n")
    assert stamp(doc, "One store.", ["adr", "docs"], None, lambda: CLOCK, RULES) == []
    assert doc.read_text() == BLOCK + "\n# ADR\n"


@pytest.mark.req("FM-09")
def test_frontmatter_stamp_takes_a_given_timestamp(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("# ADR\n")
    assert stamp(doc, "One store.", ["adr"], "2025-01-02T03:04:05Z", lambda: CLOCK, RULES) == []
    assert "timestamp: 2025-01-02T03:04:05Z\n" in doc.read_text()


@pytest.mark.req("FM-09")
def test_frontmatter_stamp_refuses_a_file_with_a_block_and_a_bad_block(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("---\nanything\n---\n\n# ADR\n")
    assert [f.code for f in stamp(doc, "One store.", ["adr"], None, lambda: CLOCK, RULES)] == ["WR-01"]
    assert doc.read_text() == "---\nanything\n---\n\n# ADR\n"
    plain = tmp_path / "plain.md"
    plain.write_text("# ADR\n")
    found = stamp(plain, 'Say "no"', ["memo"], None, lambda: CLOCK, RULES)
    assert [f.code for f in found] == ["FB-03", "FB-04"]
    assert plain.read_text() == "# ADR\n"


@pytest.mark.req("FM-10")
def test_frontmatter_restore_puts_the_committed_block_back(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("# ADR\n\nNew text.\n")
    git = FakeGit({"doc.md": BLOCK + "\n# ADR\n\nOld text.\n"})
    assert restore(doc, tmp_path, git) == []
    assert doc.read_text() == BLOCK + "\n# ADR\n\nNew text.\n"
    assert restore(doc, tmp_path, FakeGit({})) == []
    assert doc.read_text() == BLOCK + "\n# ADR\n\nNew text.\n"


@pytest.mark.req("FM-10")
def test_frontmatter_restore_without_a_committed_block_is_wr02(tmp_path: Path) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("# ADR\n")
    assert [f.code for f in restore(doc, tmp_path, FakeGit({"doc.md": "# ADR\n"}))] == ["WR-02"]
    assert [f.code for f in restore(doc, tmp_path, FakeGit({}))] == ["WR-02"]
    assert doc.read_text() == "# ADR\n"
