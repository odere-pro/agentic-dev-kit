from __future__ import annotations

import subprocess
import sys

import pytest

from devkit_regcheck import skill_docs
from devkit_regcheck.rules import REGISTRY
from devkit_regcheck.skills import SKILLS

pytestmark = pytest.mark.req("RC-16")
REGS = sorted(REGISTRY)


@pytest.mark.parametrize("reg", REGS)
def test_readme_on_disk_equals_the_render(reg: str) -> None:
    assert skill_docs.readme_path(reg).read_text(encoding="utf-8") == skill_docs.render_readme(reg)


@pytest.mark.parametrize("reg", REGS)
def test_readme_code_table_names_files_that_exist(reg: str) -> None:
    rows = [line for line in skill_docs.render_readme(reg).splitlines() if line.startswith("| `")]
    paths = [cell.strip(" `") for row in rows for cell in row.strip("|").split("|")]
    assert len(paths) >= 4
    assert [p for p in paths if not (skill_docs.PLUGIN / p).is_file()] == []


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


def test_reg_review_example_equals_the_drift_output() -> None:
    code, output = _run("drift")
    assert f"```text\n{output}\n```" in _example("reg-review")
    assert f"Exit code: {code}." in _example("reg-review")


def test_compliance_review_example_has_the_two_summary_lines() -> None:
    _, checks = _run("--reg", "all")
    _, drift = _run("drift")
    assert f"```text\n{checks.splitlines()[-1]}\n{drift.splitlines()[-1]}\n```" in _example("compliance-review")
