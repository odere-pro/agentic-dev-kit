from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE_WRITERS = ("agents/developer.md", "agents/worker.md", "skills/team-run/SKILL.md")
RULE = "A new feature folder gets its `AGENTS.md` and its `TODO.md` in the same change"


@pytest.mark.req("TB-31")
@pytest.mark.parametrize("rel", CODE_WRITERS)
def test_tb31_code_writer_gives_each_new_feature_folder_its_context_docs(rel: str) -> None:
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert RULE in text
    assert "not into code" in text
