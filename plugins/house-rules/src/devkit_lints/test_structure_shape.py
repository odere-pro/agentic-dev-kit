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
    assert front_matter(["---", "a: [1", "---", "# x"]) == (None, ["# x"])
    assert front_matter(["# x"]) == (None, ["# x"])


def test_clean_files_have_no_problems_and_a_wrong_count_is_reported() -> None:
    assert agents_problems(AGENTS, "parser") == []
    assert todo_problems(TODO, "parser") == ([], None)
    problems, mismatch = todo_problems(TODO.replace("1 open items", "2 open items"), "parser")
    assert (problems, mismatch) == ([], "the bottom line says 2 open items, the table has 1")
