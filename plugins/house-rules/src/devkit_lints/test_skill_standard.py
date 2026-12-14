from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from devkit_lints import skill_new, skill_standard

pytestmark = pytest.mark.req("HR-34")

SKILL = "plugins/p/skills/tool-run"


@pytest.fixture
def made(marketplace: Path) -> Path:
    assert skill_new.main(["--spec", str(marketplace / "spec.toml"), "--root", str(marketplace)]) == 0
    return marketplace


def _gaps(root: Path) -> list[str]:
    lines, _, _ = skill_standard.report(root, "p:tool-run")
    return lines


def test_a_skill_made_by_skill_new_is_at_the_standard(made: Path) -> None:
    assert skill_standard.report(made) == (["OK p:tool-run"], 1, 1)


def test_no_trigger_case_is_gap_s01(made: Path) -> None:
    shutil.rmtree(made / "plugins/p/evals/tool-run-trigger")
    assert "GAP p:tool-run: S-01 no trigger case (tag trigger, a grader that loads the skill)" in _gaps(made)


def test_no_negative_case_is_gap_s02(made: Path) -> None:
    shutil.rmtree(made / "plugins/p/evals/tool-run-no-trigger")
    assert _gaps(made) == [
        "GAP p:tool-run: S-02 no negative case (<skill>-no-trigger, or a grader that forbids the skill)"
    ]


def test_an_example_that_no_test_reads_is_gap_s03(made: Path) -> None:
    (made / "plugins/p/src/devkit_demo/test_skill_example_tool_run.py").unlink()
    (made / SKILL / "README.md").write_text(
        (made / SKILL / "README.md").read_text(encoding="utf-8").replace("test_skill_example_tool_run", "tool"),
        encoding="utf-8",
    )
    assert _gaps(made) == ["GAP p:tool-run: S-03 no test reads examples/tool.md"]


def test_a_bad_grader_is_gap_s04(made: Path) -> None:
    case = made / "plugins/p/evals/tool-run-behaviour/case.yaml"
    case.write_text(
        case.read_text(encoding="utf-8").replace(
            "tool: 'Bash'\n    input_match: '\\bsed", "tool: 'Edit'\n    input_match: '\\bsed"
        ),
        "utf-8",
    )
    gaps = _gaps(made)
    assert (
        "GAP p:tool-run: tool-run-behaviour: GR-01 grader 'no-shell-write' forbids Edit, which the case does not allow"
        in gaps
    )
    assert "GAP p:tool-run: tool-run-behaviour: GR-02 says 'Change no file' but has no Bash grader with max 0" in gaps


def test_a_file_that_the_readme_does_not_link_is_gap_s05(made: Path) -> None:
    (made / SKILL / "references/more.md").write_text("# More\n", encoding="utf-8")
    assert _gaps(made) == ["GAP p:tool-run: S-05 README.md does not link references/more.md"]


def test_a_readme_without_the_links_heading_is_gap_s05(made: Path) -> None:
    readme = made / SKILL / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("## References and examples", "## Files"), "utf-8")
    assert _gaps(made) == ["GAP p:tool-run: S-05 README.md has no heading '## References and examples'"]


def test_a_lint_problem_of_the_skill_is_a_gap(made: Path) -> None:
    (made / SKILL / "README.md").write_text("# tool-run\n", encoding="utf-8")
    assert "GAP p:tool-run: README.md has no heading '## What it does'" in _gaps(made)


def test_main_exits_one_and_counts_the_skills_at_the_standard(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.rmtree(made / "plugins/p/evals/tool-run-no-trigger")
    assert skill_standard.main(["--root", str(made)]) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "skill-standard: 0 of 1 skills at the standard"


def test_main_refuses_an_unknown_skill(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert skill_standard.main(["--root", str(made), "--skill", "p:none"]) == 2
    assert "no skill p:none" in capsys.readouterr().err


def test_main_exits_zero_when_each_skill_is_at_the_standard(made: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert skill_standard.main(["--root", str(made)]) == 0
    assert capsys.readouterr().out.splitlines() == ["OK p:tool-run", "skill-standard: 1 of 1 skills at the standard"]


def test_a_scaffold_without_the_launcher_line_is_a_gap(made: Path) -> None:
    (made / "plugins/p/evals/tool-run-behaviour/scaffold.py").write_text("print()\n", encoding="utf-8")
    assert _gaps(made) == ["GAP p:tool-run: tool-run-behaviour: scaffold.py line 1 is not the launcher line"]


def test_the_cases_and_tests_of_a_longer_skill_name_do_not_count_for_a_shorter_one(made: Path) -> None:
    spec = made / "spec.toml"
    spec.write_text(spec.read_text(encoding="utf-8").replace('name = "tool-run"', 'name = "tool"'), "utf-8")
    spec.write_text(
        spec.read_text(encoding="utf-8").replace('make_target = "tool-run"', 'make_target = "tool"'), "utf-8"
    )
    assert skill_new.main(["--spec", str(spec), "--root", str(made)]) == 0
    shutil.rmtree(made / "plugins/p/evals/tool-no-trigger")
    (made / "plugins/p/src/devkit_demo/test_skill_example_tool.py").unlink()
    lines, _, _ = skill_standard.report(made, "p:tool")
    assert "GAP p:tool: S-02 no negative case (<skill>-no-trigger, or a grader that forbids the skill)" in lines
    assert "GAP p:tool: S-03 no test reads examples/tool.md" in lines


def test_a_test_that_joins_the_examples_folder_and_the_file_name_reads_the_example(made: Path) -> None:
    (made / "plugins/p/src/devkit_demo/test_skill_example_tool_run.py").write_text(
        'EXAMPLES = "plugins/p/skills/tool-run/examples"\nPAGE = "tool.md"\n', encoding="utf-8"
    )
    assert _gaps(made) == ["OK p:tool-run"]


def test_a_shared_negative_case_that_forbids_the_skill_in_an_alternation_counts(made: Path) -> None:
    shutil.rmtree(made / "plugins/p/evals/tool-run-no-trigger")
    shared = made / "plugins/p/evals/all-no-trigger/graders"
    shared.mkdir(parents=True)
    (shared.parent / "prompt.md").write_text(
        "---\nallowed_tools: [Read, Skill]\ntags: [no-trigger]\n---\n\nHi.\n", "utf-8"
    )
    match = '\'"skill"\\s*:\\s*"(?:p:)?(?:tool-run|other)"\''
    grader = f"---\ntype: tool_used\ntool: Skill\ninput_match: {match}\nmin: 0\nmax: 0\n---\n"
    (shared / "none.md").write_text(grader, encoding="utf-8")
    assert _gaps(made) == ["OK p:tool-run"]
