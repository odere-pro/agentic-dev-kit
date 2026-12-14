from __future__ import annotations

from pathlib import Path

import pytest

from devkit_context.index import build, entry_of

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "context" / "good"
DOC = (
    '---\ndescription: "The design of the order interface."\ntags: [design, docs, alpha]\n'
    "timestamp: 2026-12-01T10:00:00Z\n---\n\n# Alpha design\n\n**Bottom line:** The order interface.\n\n"
    "## Interface\n\nSee [the spec](../spec/orders.md) and [the site](https://example.org).\n\n"
    "```text\n## Not a heading\n[no](missing.md)\n```\n"
)


@pytest.mark.req("CT-01")
def test_entry_holds_the_front_matter_the_headings_and_the_links() -> None:
    entry = entry_of("docs/design/alpha.md", DOC)
    assert (entry.kind, entry.tags) == ("design", ("design", "docs", "alpha"))
    assert entry.description == "The design of the order interface."
    assert entry.timestamp == "2026-12-01T10:00:00Z"
    assert (entry.title, entry.bottom_line) == ("Alpha design", "The order interface.")
    assert entry.headings == ("Alpha design", "Interface")
    assert entry.links == ("docs/spec/orders.md",)
    assert entry.lines == len(DOC.splitlines())


@pytest.mark.req("CT-01")
def test_entry_of_a_file_without_a_block_has_no_kind() -> None:
    entry = entry_of("notes.md", "# Notes\n\nText.\n")
    assert (entry.kind, entry.tags, entry.description, entry.title) == (None, (), "", "Notes")


@pytest.mark.req("CT-01")
def test_a_link_outside_the_root_is_dropped() -> None:
    entry = entry_of("a.md", "# A\n\n[out](../../x.md) [in](b.md#part)\n")
    assert entry.links == ("b.md",)


@pytest.mark.req("CT-01")
def test_build_reads_each_markdown_file_one_time_in_path_order() -> None:
    entries = build(GOOD)
    paths = [e.path for e in entries]
    assert paths == sorted(paths) and len(paths) == len(set(paths))
    assert "src/alpha/AGENTS.md" in paths and "docs/records/2026-12-01-run.md" in paths
