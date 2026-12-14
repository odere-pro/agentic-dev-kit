from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from devkit_regcheck import skill_docs
from devkit_regcheck.rules import REGISTRY
from devkit_regcheck.skills import SKILLS

pytestmark = pytest.mark.req("RC-16")
REGS = sorted(REGISTRY)
ANSWER_TEXT = "The tool only lists gaps. A person acts on each one."


@pytest.mark.parametrize("reg", REGS)
def test_readme_on_disk_equals_the_render(reg: str) -> None:
    assert skill_docs.readme_path(reg).read_text(encoding="utf-8") == skill_docs.render_readme(reg)


@pytest.mark.parametrize("reg", REGS)
def test_readme_code_table_names_files_that_exist(reg: str) -> None:
    rows = [line for line in skill_docs.render_readme(reg).splitlines() if line.startswith("| `")]
    paths = [cell.strip(" `") for row in rows for cell in row.strip("|").split("|")]
    assert len(paths) >= 4
    assert [p for p in paths if not (skill_docs.PLUGIN / p).is_file()] == []


GENERATED_HEAD = '---\ndescription: "{text}"\ntags: [generated, reg-check, skills]\ntimestamp: '


@pytest.mark.parametrize("reg", REGS)
def test_each_rendered_doc_starts_with_a_generated_block_that_names_its_skill(reg: str) -> None:
    docs = {
        skill_docs.render_readme(reg): f"The guide to the {reg} skill of reg-check, rendered from the rule registry.",
        skill_docs.example_path(reg).read_text(encoding="utf-8"): (
            f"An example of the {reg} skill: the checker on the demo app, rendered from the rule registry."
        ),
    }
    for text, description in docs.items():
        assert text.startswith(GENERATED_HEAD.format(text=description))
        assert text.split("\n---\n\n", 1)[1].startswith("# ")


def test_readme_counts_the_rules_of_the_registry() -> None:
    text = skill_docs.render_readme("gdpr")
    assert "The document has 12 rules. Code checks 10 of them. A person reviews 2 of them." in text
    assert "- `reg-gdpr-trigger`" in text


def test_only_the_document_with_a_tool_lists_the_tool_module() -> None:
    assert "ai_inventory.py" in skill_docs.render_readme("ai-act")
    assert "ai_inventory.py" not in skill_docs.render_readme("gdpr")


@pytest.mark.parametrize("reg", REGS)
def test_example_on_disk_equals_the_output_of_the_command(reg: str) -> None:
    code, output = skill_docs.demo_run(reg)
    text = skill_docs.example_path(reg).read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
    assert "no violations found by these" in output


def test_a_changed_readme_is_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(skill_docs, "render_readme", lambda reg: "changed")
    monkeypatch.setattr(skill_docs, "render_example", lambda reg: skill_docs.example_path(reg).read_text("utf-8"))
    assert skill_docs.stale() == [f"{reg}/README.md" for reg in REGISTRY]


def _run(*args: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, "-m", "devkit_regcheck", *args, "--root", str(skill_docs.DEMO), "--app", skill_docs.DEMO_APP],
        capture_output=True,
        text=True,
        timeout=skill_docs.TIMEOUT_S,
        check=False,
        env={"PYTHONPATH": ":".join(p for p in sys.path if p)},
    )
    return done.returncode, done.stdout.rstrip("\n")


def _example(skill: str) -> str:
    return (SKILLS / skill / "examples/demo.md").read_text(encoding="utf-8")


def test_router_example_equals_the_route_table() -> None:
    code, output = _run("route")
    table = output.split("\nproposed regulations.yaml")[0]
    assert f"```text\n{table}\n```" in _example("reg-router")
    assert f"Exit code: {code}." in _example("reg-router")


def _run_in(root: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, "-m", "devkit_regcheck", *args, "--root", str(root), "--app", skill_docs.DEMO_APP],
        capture_output=True,
        text=True,
        timeout=skill_docs.TIMEOUT_S,
        check=False,
        env={"PYTHONPATH": ":".join(p for p in sys.path if p)},
    )
    return done.returncode, done.stdout.rstrip("\n")


def test_reg_review_example_equals_the_answer_and_drift_output(repo: Path) -> None:
    text = _example("reg-review")
    answer = ("--rule", "GDPR-08", "--cite", "app/spec/README.md:3", "--text", ANSWER_TEXT)
    code, output = _run_in(repo, "answer", *answer)
    assert code == 0
    assert f"```text\n{output}\n```" in text
    row = (repo / "app/docs/reg-review.md").read_text(encoding="utf-8").splitlines()[-1]
    assert f"```text\n{row}\n```" in text
    code, output = _run_in(repo, "drift")
    assert f"```text\nFRESH GDPR-08\n{output.splitlines()[-1]}\n```" in text
    assert code == 0
    assert text.count("Exit code: 0.") == 2


def test_compliance_review_example_equals_the_review_output() -> None:
    code, output = _run("review")
    assert f"```text\n{output}\n```" in _example("compliance-review")
    assert f"Exit code: {code}." in _example("compliance-review")


@pytest.mark.req("R5-S2")
def test_compliance_review_example_states_the_strict_last_line() -> None:
    code, output = _run("review", "--strict")
    assert code == 1
    assert f"the same run exits 1. Its last line is then `{output.splitlines()[-1]}`." in _example("compliance-review")
