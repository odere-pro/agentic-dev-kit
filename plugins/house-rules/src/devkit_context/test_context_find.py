from __future__ import annotations

import pytest

from devkit_context.find import Query, cut, find
from devkit_context.index import Entry, entry_of


def doc(path: str, kind: str, tags: str, description: str, body: str = "") -> Entry:
    head = f'---\ndescription: "{description}"\ntags: [{kind}, {tags}]\ntimestamp: 2026-12-01T10:00:00Z\n---\n\n'
    return entry_of(path, head + body)


ENTRIES = [
    doc("docs/a.md", "adr", "docs", "Keep the cache small.", "# Store\n\n## Cache\n\nZEBRAWORD cache\n"),
    doc("docs/b.md", "adr", "docs, alpha", "Use one store.", "# Cache rules\n\nText.\n"),
    doc("docs/c.md", "design", "docs, alpha", "The order interface.", "# Orders\n\n## Cache\n"),
    doc("docs/r.md", "record", "docs, alpha", "The run found a cache fault.", "# Run\n"),
]


def paths(query: Query) -> list[str]:
    return [h.entry.path for h in find(ENTRIES, query)]


@pytest.mark.req("CT-02")
def test_find_filters_by_kind_tag_and_path() -> None:
    assert paths(Query(kinds=("adr",))) == ["docs/a.md", "docs/b.md"]
    assert paths(Query(tags=("alpha", "docs"))) == ["docs/b.md", "docs/c.md"]
    assert paths(Query(path="docs/c*")) == ["docs/c.md"]
    assert paths(Query(tags=("alpha",), kinds=("adr",))) == ["docs/b.md"]


@pytest.mark.req("CT-02")
def test_each_text_term_must_match_a_field() -> None:
    assert paths(Query(text="cache small")) == ["docs/a.md"]
    assert paths(Query(text="nothing-like-this")) == []


@pytest.mark.req("CT-03")
def test_a_description_match_ranks_above_a_title_and_a_heading_match() -> None:
    assert paths(Query(text="cache")) == ["docs/a.md", "docs/b.md", "docs/c.md"]


@pytest.mark.req("CT-03")
def test_a_tie_sorts_by_path_and_cut_counts_the_rest() -> None:
    hits = find(ENTRIES, Query())
    assert [h.entry.path for h in hits] == ["docs/a.md", "docs/b.md", "docs/c.md"]
    kept, rest = cut(hits, 2)
    assert (len(kept), rest) == (2, 1)
    assert cut(hits, 10)[1] == 0


@pytest.mark.req("CT-04")
def test_records_stay_out_unless_asked_for() -> None:
    assert "docs/r.md" not in paths(Query(text="cache"))
    assert "docs/r.md" in paths(Query(text="cache", records=True))
    assert paths(Query(kinds=("record",))) == ["docs/r.md"]


@pytest.mark.req("CT-05")
def test_body_search_gives_a_count_and_no_body_text() -> None:
    hits = find(ENTRIES, Query(text="zebraword", body=True))
    assert [(h.entry.path, h.body_matches) for h in hits] == [("docs/a.md", 1)]
    assert "ZEBRAWORD" not in str(hits[0].as_dict())
    assert find(ENTRIES, Query(text="zebraword")) == []
