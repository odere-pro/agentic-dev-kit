from __future__ import annotations

import re
from pathlib import Path

import pytest

from devkit_lints import eval_graders, eval_scaffolds, skill_new, skill_spec, skill_standard
from devkit_lints.skill_layout import check_layout
from devkit_lints.skill_lint import Plugin, check_skills, frontmatter

pytestmark = pytest.mark.req("HR-36")

REPO = Path(__file__).resolve().parents[4]
SKILL = REPO / ".claude/skills/skill-new"
PROJECT = Plugin("project", REPO, REPO / ".claude/skills", (), False, SKILL / "evals")
SAMPLE = re.compile(r"```toml\n(.*?)```", re.S)


def _sample(tmp_path: Path) -> Path:
    found = SAMPLE.search((SKILL / "references/spec.md").read_text(encoding="utf-8"))
    assert found is not None
    path = tmp_path / "style-report.toml"
    path.write_text(found.group(1), encoding="utf-8")
    return path


def test_the_sample_spec_loads(tmp_path: Path) -> None:
    spec = skill_spec.load(_sample(tmp_path), REPO)
    assert (spec.plugin, spec.name, spec.commands[0].module) == (
        "house-rules",
        "style-report",
        "devkit_lints.ste_check",
    )


def test_the_example_holds_the_real_output_of_a_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    if (REPO / "plugins/house-rules/skills/style-report").exists():
        pytest.skip("the sample skill exists, so the dry run keeps its files")
    code = skill_new.main(["--spec", str(_sample(tmp_path)), "--root", str(REPO), "--dry-run"])
    out = capsys.readouterr().out.rstrip("\n")
    text = (SKILL / "examples/run.md").read_text(encoding="utf-8")
    assert f"```text\n{out}\n```" in text
    assert f"Exit code: {code}." in text


def test_the_project_skill_follows_the_skill_rules() -> None:
    assert frontmatter(SKILL / "SKILL.md")["name"] == "skill-new"
    assert check_skills(REPO, PROJECT) == []
    assert check_layout(PROJECT) == []
    assert skill_standard.link_gaps(SKILL, (SKILL / "README.md").read_text(encoding="utf-8")) == []


def test_the_project_skill_has_a_trigger_a_behaviour_and_a_negative_case() -> None:
    assert skill_standard.case_gaps(PROJECT, "skill-new") == []
    assert sorted(c.name for c in eval_graders.cases(PROJECT)) == [
        "skill-new-behaviour",
        "skill-new-no-trigger",
        "skill-new-trigger",
    ]


def test_the_eval_cases_follow_the_grader_rules() -> None:
    assert eval_graders.check([PROJECT]) == []


def test_the_behaviour_case_checks_the_output_and_forbids_hand_writes() -> None:
    case = eval_graders.load_case(SKILL / "evals/skill-new-behaviour")
    assert case is not None
    names = {g["name"] for g in case.graders}
    assert {"runs-skill-new", "runs-skill-standard", "reports-the-pass", "no-hand-write-in-plugins", "judge"} <= names
    never = next(g for g in case.graders if g["name"] == "no-hand-write-in-plugins")
    assert re.search(never["input_match"], '{"file_path": "/w/plugins/p/skills/tool-run/SKILL.md"}')
    assert not re.search(never["input_match"], '{"file_path": "/w/out/tool-run.toml"}')


def test_the_scaffold_starts_with_the_launcher_line() -> None:
    first = (SKILL / "evals/skill-new-behaviour/scaffold.py").read_text(encoding="utf-8").splitlines()[0]
    assert first == eval_scaffolds.LAUNCHER
