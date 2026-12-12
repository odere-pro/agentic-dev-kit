from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE_WRITERS = ("agents/developer.md", "agents/worker.md", "skills/team-run/SKILL.md")
HANDLING = ("do the work", "move the text", "TODO.md", "delete the comment")


@pytest.mark.req("TB-22")
@pytest.mark.parametrize("rel", CODE_WRITERS)
def test_tb22_code_writer_forbids_comments_and_names_the_three_ways_out(rel: str) -> None:
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert "Do not add comments in code" in text
    assert "docstring" in text.lower() and "directive" in text.lower()
    for phrase in HANDLING:
        assert phrase in text, f"{rel} lacks {phrase!r}"
    assert "owner or a ticket" in text
