from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import bash_tools

pytestmark = pytest.mark.req("SO-05")


def test_tool_items_split_a_string_at_commas_outside_a_form() -> None:
    data: dict[str, object] = {"allowed-tools": "Read, Bash(make a, b), Bash", "tools": ["Grep"]}
    assert bash_tools.tool_items(data) == ["Read", "Bash(make a, b)", "Bash", "Grep"]


def test_guarded_agents_read_the_set_of_a_registered_guard(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "hooks").mkdir()
    (tmp_path / "scripts/guard.py").write_text('RESTRICTED_AGENTS = frozenset({"a", 3})\n', encoding="utf-8")
    hooks = '{"hooks": {"PreToolUse": [{"matcher": "Bash|Edit", "hooks": [{"command": "python3 scripts/guard.py"}]}]}}'
    (tmp_path / "hooks/hooks.json").write_text(hooks, encoding="utf-8")
    assert bash_tools.guarded_agents(tmp_path) == frozenset({"a"})
    (tmp_path / "hooks/hooks.json").write_text(hooks.replace("Bash|Edit", "(bad"), encoding="utf-8")
    assert bash_tools.guarded_agents(tmp_path) == frozenset()
    (tmp_path / "hooks/hooks.json").write_text(hooks.replace("Bash|Edit", "*"), encoding="utf-8")
    (tmp_path / "scripts/guard.py").write_text("def x(:\n", encoding="utf-8")
    assert bash_tools.guarded_agents(tmp_path) == frozenset()
