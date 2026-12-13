from __future__ import annotations

import pytest

from devkit_lints.ste_prose import Block, prose_blocks, split_sentences

pytestmark = pytest.mark.req("SO-07")

TEXT = """---
title: x
---
# Head

First line
goes on.

1. Do this.
- An item.

```
code here
```
| a | b |
"""


def test_prose_blocks_skip_front_matter_fences_tables_and_headings() -> None:
    assert prose_blocks(TEXT) == [
        Block(6, "First line goes on.", False),
        Block(9, "Do this.", True),
        Block(10, "An item.", False),
    ]


def test_sentences_split_at_the_end_marks_and_list_dots() -> None:
    assert split_sentences('One. Two? "Three" · four') == ["One.", "Two?", '"Three"', "four"]
    assert split_sentences("  ") == []
