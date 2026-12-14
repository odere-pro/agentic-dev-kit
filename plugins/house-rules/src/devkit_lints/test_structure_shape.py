from __future__ import annotations

import pytest

from devkit_lints.structure_shape import agents_problems, front_matter, todo_problems

pytestmark = pytest.mark.req("HR-28")

AGENTS = """---
description: Parses bank files.
tags: [parser]
timestamp: 2026-12-12T10:00:00Z
---

# parser

**Bottom line:** It reads one file.

## Why

## How
"""

TODO = """---
description: Open items.
tags: [parser]
timestamp: 2026-12-12T10:00:00Z
---

# TODO: parser

**Bottom line:** 1 open items. Remove an item when it is done.

| Item | Why it is open | Who decides |
|---|---|---|
| Add CSV | Not asked yet | Owner |
"""


def test_front_matter_with_an_unquoted_timestamp_reads_as_text() -> None:
    data, body = front_matter(AGENTS.splitlines())
    assert data == {"description": "Parses bank files.", "tags": ["parser"], "timestamp": "2026-12-12T10:00:00Z"}
    assert body[1] == "# parser"


def test_bad_front_matter_counts_as_none() -> None:
    assert front_matter(["---", "a: [1", "---", "# x"]) == ({"a": "[1"}, ["# x"])
    assert front_matter(["---", "a: 1"]) == (None, ["---", "a: 1"])
    assert front_matter(["# x"]) == (None, ["# x"])


def test_clean_files_have_no_problems_and_a_wrong_count_is_reported() -> None:
    assert agents_problems(AGENTS, "parser") == []
    assert todo_problems(TODO, "parser") == ([], None)
    problems, mismatch = todo_problems(TODO.replace("1 open items", "2 open items"), "parser")
    assert (problems, mismatch) == ([], "the bottom line says 2 open items, the table has 1")


@pytest.mark.req("FM-12")
def test_frontmatter_parser_reads_the_folder_docs_and_checks_the_kind() -> None:
    data, _ = front_matter(AGENTS.replace("Parses bank files.", '"Parses bank files."').splitlines())
    assert data == {"description": "Parses bank files.", "tags": ["parser"], "timestamp": "2026-12-12T10:00:00Z"}
    assert agents_problems(AGENTS, "parser", "agents") == ["the first tag is not the kind agents"]
    assert agents_problems(AGENTS.replace("[parser]", "[agents, parser]"), "parser", "agents") == []
    assert todo_problems(TODO, "parser", "todo") == (["the first tag is not the kind todo"], None)
    assert todo_problems(TODO.replace("[parser]", "[todo, parser]"), "parser", "todo") == ([], None)
    assert agents_problems(AGENTS.replace("tags: [parser]", "tags: [parser"), "parser", "agents") == [
        "front matter has no tags"
    ]


@pytest.mark.req("FM-12")
def test_frontmatter_fence_with_a_trailing_space_passes_only_without_the_table() -> None:
    spaced = AGENTS.replace("---\ndescription", "--- \ndescription")
    assert agents_problems(spaced, "parser") == []
    assert agents_problems(spaced, "parser", "agents")[0] == "no front matter"
