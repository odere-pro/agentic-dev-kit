from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import eval_graders, skill_lint

pytestmark = pytest.mark.req("HR-31")

REPO = Path(__file__).resolve().parents[4]
SKILL_USED = """  - name: 'skill-used'
    type: 'tool_used'
    tool: 'Skill'
    input_match: '"skill"\\s*:\\s*"s"'
    min: 1
"""


def _never(tool: str, pattern: str) -> str:
    head = f"  - name: 'never'\n    type: 'tool_used'\n    tool: '{tool}'\n"
    return head + f"    input_match: '{pattern}'\n    min: 0\n    max: 0\n"


def _case(root: Path, name: str, prompt: str, tools: str, graders: str) -> Path:
    folder = root / "evals" / name
    folder.mkdir(parents=True)
    text = (
        f'schema_version: "1.0"\nname: {name}\ntags: [behaviour]\nexecution:\n'
        f"  allowed_tools: [{tools}]\n  prompt: >-\n    {prompt}\ngraders:\n{graders}"
    )
    (folder / "case.yaml").write_text(text, encoding="utf-8")
    return folder


def _problems(root: Path) -> list[str]:
    (root / ".claude-plugin").mkdir(exist_ok=True)
    (root / ".claude-plugin/plugin.json").write_text('{"name": "p"}', encoding="utf-8")
    return eval_graders.check([skill_lint.load_plugin(root)])


def test_the_reg_check_cases_follow_the_grader_rules() -> None:
    assert eval_graders.check([skill_lint.load_plugin(REPO / "plugins/reg-check")]) == []


def test_a_read_only_case_with_the_shell_write_grader_passes(tmp_path: Path) -> None:
    never = _never("Bash", eval_graders.SHELL_WRITE)
    _case(tmp_path, "good", "Report it. Change no file.", "Read, Skill, Bash", SKILL_USED + never)
    assert _problems(tmp_path) == []


def test_a_never_grader_on_a_tool_that_the_case_does_not_allow_is_a_finding(tmp_path: Path) -> None:
    _case(tmp_path, "c", "Report it.", "Read, Skill", SKILL_USED + _never("Edit", ".*"))
    assert _problems(tmp_path) == ["p:c: GR-01 grader 'never' forbids Edit, which the case does not allow"]


def test_a_read_only_case_with_bash_and_no_shell_write_grader_is_a_finding(tmp_path: Path) -> None:
    _case(tmp_path, "c", "Report it. Change no file.", "Read, Skill, Bash", SKILL_USED)
    assert _problems(tmp_path) == ["p:c: GR-02 says 'Change no file' but has no Bash grader with max 0"]


def test_a_shell_write_grader_that_misses_a_write_names_the_write(tmp_path: Path) -> None:
    _case(tmp_path, "c", "Report it. Change no file.", "Read, Skill, Bash", SKILL_USED + _never("Bash", "sed -i"))
    found = _problems(tmp_path)
    assert found[0].startswith("p:c: GR-02 the Bash grader lets 'perl -pi")
    assert len(found) == len(eval_graders.SHELL_WRITES) - 1


def test_a_shell_write_grader_that_blocks_a_read_names_the_read(tmp_path: Path) -> None:
    pattern = eval_graders.SHELL_WRITE + "|grep"
    _case(tmp_path, "c", "Report it. Change no file.", "Read, Skill, Bash", SKILL_USED + _never("Bash", pattern))
    assert _problems(tmp_path) == ["p:c: GR-02 the Bash grader blocks the read 'grep -rn consent app/src'"]


def test_a_grader_that_cannot_fail_is_a_finding(tmp_path: Path) -> None:
    loose = "  - name: 'loose'\n    type: 'tool_used'\n    tool: 'Read'\n    min: 0\n"
    _case(tmp_path, "c", "Report it.", "Read, Skill", SKILL_USED + loose)
    assert _problems(tmp_path) == ["p:c: GR-03 grader 'loose' cannot fail (min 0 and no max)"]


def test_a_prompt_case_reads_its_tools_from_the_front_matter(tmp_path: Path) -> None:
    folder = tmp_path / "evals/c"
    (folder / "graders").mkdir(parents=True)
    (folder / "prompt.md").write_text("---\nallowed_tools: [Read, Skill]\ntags: [trigger]\n---\n\nHi.\n", "utf-8")
    (folder / "graders/never.md").write_text("---\ntype: tool_used\ntool: Bash\nmax: 0\n---\n", "utf-8")
    assert _problems(tmp_path) == ["p:c: GR-01 grader 'never' forbids Bash, which the case does not allow"]


def test_main_prints_each_finding_and_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _case(tmp_path, "c", "Report it.", "Read, Skill", SKILL_USED + _never("Edit", ".*"))
    _problems(tmp_path)
    assert eval_graders.main(["--plugin", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "eval-graders: 1 problems in 1 cases"


def test_main_exits_zero_on_clean_cases(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _case(tmp_path, "c", "Report it.", "Read, Skill", SKILL_USED)
    _problems(tmp_path)
    assert eval_graders.main(["--plugin", str(tmp_path)]) == 0
    assert "0 problems" in capsys.readouterr().out


@pytest.mark.req("FM-01")
def test_frontmatter_grader_with_an_inline_flag_is_gr04(tmp_path: Path) -> None:
    inline = "  - name: 'flagged'\n    type: 'regex'\n    pattern: '(?m)^# Limits'\n"
    keyed = "  - name: 'keyed'\n    type: 'regex'\n    pattern: '^# Limits'\n    flags: 'm'\n"
    _case(tmp_path, "c", "Report it.", "Read, Skill", SKILL_USED + inline + keyed)
    assert _problems(tmp_path) == [
        "p:c: GR-04 grader 'flagged' has an inline flag: the grader engine is JavaScript, use the flags key"
    ]
