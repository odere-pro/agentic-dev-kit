from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from devkit_config.yaml_subset import load as load_yaml
from devkit_lints import eval_render, skill_lint, skill_render, skill_spec

pytestmark = pytest.mark.req("HR-35")


def _spec(root: Path, old: str = "", new: str = "") -> skill_spec.Spec:
    path = root / "spec.toml"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return skill_spec.load(path, root)


def test_a_description_with_quotes_reads_back_the_same(marketplace: Path) -> None:
    spec = _spec(marketplace, "copy its report.", 'copy its \\"report\\" as is.')
    path = marketplace / "SKILL.md"
    path.write_text(skill_render.render_skill_md(spec), encoding="utf-8")
    assert skill_lint.frontmatter(path)["description"] == spec.description


def test_the_example_test_quotes_each_argument(marketplace: Path) -> None:
    spec = _spec(marketplace, 'args = ["--count", "2"]', 'args = ["--name", "a \\"b\\""]')
    text = skill_render.render_test(spec)
    assert '("skills/tool-run/examples/tool.md", "devkit_demo.tool", ("--name", "a \\"b\\"")),' in text
    assert "parents[2]" in text


def test_one_argument_is_a_tuple_of_one(marketplace: Path) -> None:
    spec = _spec(marketplace, 'args = ["--count", "2"]', 'args = ["--all"]')
    assert '("--all",)' in skill_render.render_test(spec)


def test_two_commands_of_one_module_get_two_example_pages(marketplace: Path) -> None:
    spec = _spec(marketplace, "[reference]", '[[commands]]\nmodule = "devkit_demo.tool"\nargs = []\n\n[reference]')
    assert [rel for rel, _ in skill_render.example_paths(spec)] == [
        "skills/tool-run/examples/tool.md",
        "skills/tool-run/examples/tool-2.md",
    ]


def test_a_write_skill_gets_the_edit_tools_and_no_shell_write_grader(marketplace: Path) -> None:
    spec = _spec(marketplace, " Change no file.", " Fix the files.")
    assert "Edit, Write" in skill_render.render_skill_md(spec)
    case = eval_render.render_evals(spec)["evals/tool-run-behaviour/case.yaml"]
    assert "no-shell-write" not in case
    assert load_yaml(case)["execution"]["allowed_tools"] == ["Read", "Glob", "Grep", "Skill", "Bash", "Edit", "Write"]


def test_the_behaviour_case_is_valid_yaml_with_a_folded_prompt(marketplace: Path) -> None:
    spec = _spec(marketplace, "and report the result.", "and report the result: one line.")
    case = load_yaml(eval_render.render_evals(spec)["evals/tool-run-behaviour/case.yaml"])
    assert case["execution"]["prompt"] == spec.evals["behaviour"]
    assert [g["name"] for g in case["graders"]] == [
        "skill-used",
        "runs-the-command",
        "reports-the-result",
        "no-shell-write",
    ]
    assert re.search(case["graders"][1]["input_match"], '{"command": "make tool-run"}')


@pytest.mark.req("FM-01")
def test_frontmatter_runs_grader_needs_the_module_call_not_the_folder_name(marketplace: Path) -> None:
    spec = _spec(marketplace, "and report the result.", "and report the result: one line.")
    runs = load_yaml(eval_render.render_evals(spec)["evals/tool-run-behaviour/case.yaml"])["graders"][1]["input_match"]
    assert re.search(runs, '{"command": "uv run python -m devkit_demo.tool --count 2"}')
    assert re.search(runs, '{"command": "PYTHONPATH=src python3 -m  devkit_demo.tool"}')
    assert not re.search(runs, '{"command": "ls src/devkit_demo/tool.py"}')
    assert not re.search(runs, '{"command": "python3 -m devkit_demo.toolbox"}')


def test_the_make_target_is_added_only_when_it_is_missing(marketplace: Path) -> None:
    spec = _spec(marketplace)
    assert eval_render.make_target(spec, "tool-run: ## held\n") == ""
    assert eval_render.make_target(spec, "") == (
        "\n.PHONY: tool-run\ntool-run: ## Run the tool on the project\n\t$(DEVKIT_PYTHON) -m devkit_demo.tool $(ARGS)\n"
    )


@pytest.mark.parametrize("width", [10, 60, 100])
def test_each_line_of_the_example_test_fits_the_line_limit(marketplace: Path, width: int) -> None:
    args = ["a" * width, "--profile", "b" * width]
    spec = _spec(marketplace, 'args = ["--count", "2"]', f"args = {args!r}".replace("'", '"'))
    text = skill_render.render_test(spec)
    assert max(len(line) for line in text.splitlines()) <= skill_render.LINE
    runs = ast.literal_eval(text.split("RUNS = ", 1)[1].split("\nTIMEOUT_S", 1)[0])
    assert runs == [("skills/tool-run/examples/tool.md", "devkit_demo.tool", tuple(args))]
