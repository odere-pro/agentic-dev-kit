from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import skill_evals, skill_lint

pytestmark = pytest.mark.req("R5-B1")
ROOT = Path(__file__).resolve().parents[4]
SKILL = '---\nname: {name}\ndescription: "Do it. Use when asked."\n---\n\nBody.\n'
TRIGGER = "---\ntags: [trigger, smoke]\n---\n\nAsk.\n"
GRADER = '---\ntype: tool_used\ntool: Skill\ninput_match: \'"skill"\\s*:\\s*"(?:p:)?{name}"\'\n---\n'
CASE = (
    "name: {name}-run\ntags: {tags}\nruns: 3\ngraders:\n  - name: 'skill-used'\n    type: 'tool_used'\n"
    "    tool: 'Skill'\n    input_match: '\"skill\"\\s*:\\s*\"(?:p:)?{name}\"'\n    min: 1\n"
)


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _plugin(tmp_path: Path, skills: tuple[str, ...]) -> Path:
    _write(tmp_path, ".claude-plugin/plugin.json", '{"name": "p"}')
    for name in skills:
        _write(tmp_path, f"skills/{name}/SKILL.md", SKILL.format(name=name))
        _write(tmp_path, f"evals/{name}-trigger/prompt.md", TRIGGER)
        _write(tmp_path, f"evals/{name}-trigger/graders/loads.md", GRADER.format(name=name))
    return tmp_path


def _problems(root: Path) -> list[str]:
    return skill_evals.check(root, skill_lint.plugins(root))


def test_a_skill_with_only_a_trigger_case_is_named(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha", "beta"))

    assert _problems(root) == [
        "p:alpha: no behaviour eval case (a case that names the skill and has no trigger tag)",
        "p:beta: no behaviour eval case (a case that names the skill and has no trigger tag)",
    ]


def test_a_yaml_case_without_the_trigger_tag_counts(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha", "beta"))
    _write(root, "evals/alpha-run/case.yaml", CASE.format(name="alpha", tags="[behaviour, output]"))

    assert [p.split(":")[1] for p in _problems(root)] == ["beta"]


def test_a_yaml_case_with_the_trigger_tag_does_not_count(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    _write(root, "evals/alpha-run/case.yaml", CASE.format(name="alpha", tags="[trigger, output]"))

    assert len(_problems(root)) == 1


def test_a_prompt_case_without_the_trigger_tag_counts(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    _write(root, "evals/alpha-out/prompt.md", TRIGGER.replace("trigger, smoke", "output"))
    _write(root, "evals/alpha-out/graders/loads.md", GRADER.format(name="alpha"))

    assert _problems(root) == []


def test_a_case_for_another_skill_does_not_count(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha", "beta"))
    _write(root, "evals/beta-run/case.yaml", CASE.format(name="beta", tags="[output]"))

    assert [p.split(":")[1] for p in _problems(root)] == ["alpha"]


def test_a_skill_in_the_trigger_only_list_is_exempt(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha", "beta"))
    _write(root, "devkit.toml", '[skills]\ntrigger_only = ["alpha"]\n')

    assert [p.split(":")[1] for p in _problems(root)] == ["beta"]


def test_a_bad_trigger_only_value_is_one_problem(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    _write(root, "devkit.toml", '[skills]\ntrigger_only = "alpha"\n')

    assert _problems(root) == ["devkit.toml [skills] trigger_only must be a list of text values"]


def test_tags_read_the_inline_list() -> None:
    assert skill_evals.tags("---\ntags: [a, 'b', \"c\"]\n---\n") == ("a", "b", "c")
    assert skill_evals.tags("name: x\n") == ()


def test_the_real_marketplace_has_a_behaviour_case_for_each_skill() -> None:
    assert _problems(ROOT) == []


def test_a_yaml_case_may_keep_its_graders_in_a_graders_folder(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    _write(root, "evals/alpha-mixed/case.yaml", "name: alpha-mixed\ntags: [skill, workflow]\ngraders:\n  - name: x\n")
    _write(root, "evals/alpha-mixed/graders/loads.md", GRADER.format(name="alpha"))

    assert _problems(root) == []


def test_a_regex_grader_that_lists_the_name_does_not_count(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    text = "name: alpha-run\ntags: [output]\ngraders:\n  - name: 'names'\n    pattern: '(?:alpha|beta)'\n"
    _write(root, "evals/alpha-run/case.yaml", text)

    assert len(_problems(root)) == 1


def test_a_grader_that_forbids_the_skill_does_not_count(tmp_path: Path) -> None:
    root = _plugin(tmp_path, ("alpha",))
    _write(root, "evals/alpha-none/prompt.md", TRIGGER.replace("trigger, smoke", "no-trigger"))
    _write(root, "evals/alpha-none/graders/none.md", GRADER.format(name="alpha").replace("---\n", "max: 0\n---\n", 1))

    assert len(_problems(root)) == 1
