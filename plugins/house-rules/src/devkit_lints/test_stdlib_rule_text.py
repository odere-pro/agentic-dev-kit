from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.req("SO-09")

PLUGINS = Path(__file__).resolve().parents[3]


def _text(rel: str) -> str:
    return (PLUGINS / rel).read_text(encoding="utf-8")


def test_the_working_rule_has_the_stdlib_section_with_its_scope_reason_and_check() -> None:
    text = _text("house-rules/rules/working.md")
    section = text.split("## 6. Plugin and hook code", 1)[1]
    for words in (
        "standard library only",
        "do not apply to the app code",
        'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"',
        "does not open the network",
        "devkit_config.yaml_subset",
        "Each module has a test",
        "blast radius",
        "python -m devkit_lints.lint_imports",
    ):
        assert words in section, words


@pytest.mark.parametrize(
    ("rel", "words"),
    [
        ("house-rules/skills/build-step/SKILL.md", "python -m devkit_lints.lint_imports"),
        ("house-rules/skills/verify/SKILL.md", "`lint-imports`"),
        ("team-build/agents/developer.md", "python -m devkit_lints.lint_imports"),
        ("team-build/agents/worker.md", "python -m devkit_lints.lint_imports"),
    ],
)
def test_each_builder_skill_and_agent_names_the_rule_and_its_check(rel: str, words: str) -> None:
    text = _text(rel)
    assert "standard library only" in text or "`lint-imports`" in text
    assert words in text
