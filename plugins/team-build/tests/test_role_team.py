import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ROLES = {
    "product-manager": "opus",
    "engineering-manager": "opus",
    "developer": "sonnet",
    "document-author": "sonnet",
    "qa": "haiku",
    "privacy-officer": "opus",
}
READ_ONLY = ("product-manager", "engineering-manager", "qa", "privacy-officer")
BANNED_WORDS = re.compile(r"\b(GP|clinic|assessors|bank data)\b")
CASE_WORDS = re.compile(
    "|".join(
        (
            "referral" + "-check",
            "ticket" + "-radar",
            "ref" + "check",
            "case" + "shared",
            "c" + "gm",
            "ac" + "me",
            "re" + "hearsal",
        )
    )
    + r"|\b[RT]-M\d+",
    re.I,
)
TEMPLATE_SECTIONS = (
    "Audience",
    "Lanes",
    "Gates",
    "Red lines",
    "Cut order",
    "Never-cut line",
    "Product sources",
    "Design sources",
    "Frozen files",
    "Log command",
)


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def front(name: str) -> dict[str, object]:
    data = yaml.safe_load(text(f"agents/{name}.md").split("---")[1])
    assert isinstance(data, dict)
    return data


def tools(name: str) -> set[str]:
    return {t.strip() for t in str(front(name)["tools"]).split(",")}


@pytest.mark.req("TB-09")
@pytest.mark.parametrize("name,model", sorted(ROLES.items()))
def test_tb09_role_agent_sets_name_and_model(name: str, model: str) -> None:
    fm = front(name)
    assert fm["name"] == name
    assert not name.startswith("team-")
    assert fm["model"] == model


@pytest.mark.req("TB-10")
@pytest.mark.parametrize("name", sorted(ROLES))
def test_tb10_step_one_reads_the_profile_the_request_names(name: str) -> None:
    body = text(f"agents/{name}.md").split("---", 2)[2]
    first = re.search(r"^1\. (.+)$", body, re.M)
    assert first is not None
    assert "PROFILE.md" in first.group(1)
    assert "request names" in first.group(1)


@pytest.mark.req("TB-11")
@pytest.mark.parametrize("name", READ_ONLY)
def test_tb11_read_only_roles_have_no_write_or_edit_tool(name: str) -> None:
    assert not tools(name) & {"Write", "Edit", "NotebookEdit"}


@pytest.mark.req("TB-11")
@pytest.mark.parametrize("name", sorted(ROLES))
def test_tb11_role_returns_short_json_with_handover(name: str) -> None:
    body = text(f"agents/{name}.md")
    assert "30 lines" in body
    assert "handover" in body


@pytest.mark.req("TB-12")
@pytest.mark.parametrize("name", sorted(ROLES))
def test_tb12_role_agent_holds_no_project_word(name: str) -> None:
    body = text(f"agents/{name}.md")
    assert not BANNED_WORDS.search(body)
    assert not CASE_WORDS.search(body)


@pytest.mark.req("TB-13")
@pytest.mark.parametrize("section", TEMPLATE_SECTIONS)
def test_tb13_profile_template_has_section(section: str) -> None:
    body = text("skills/team-run/references/PROFILE.md")
    assert re.search(rf"^##+ .*{re.escape(section)}", body, re.M | re.I)


@pytest.mark.req("TB-13")
def test_tb13_profile_template_has_no_case_word() -> None:
    assert not CASE_WORDS.search(text("skills/team-run/references/PROFILE.md"))


@pytest.mark.req("TB-19")
def test_tb19_team_run_has_three_modes() -> None:
    body = text("skills/team-run/SKILL.md")
    assert "Solo mode (default)" in body
    assert "Team mode runs only on request" in body
    assert "Role team" in body
    assert "deliver.js" in body
    assert "team-build.js" in body
    assert "profile path" in body


@pytest.mark.req("TB-20")
def test_tb20_manifest_version_and_workflows() -> None:
    manifest = json.loads(text(".claude-plugin/plugin.json"))
    assert manifest["version"] == "0.5.0"
    assert manifest["workflows"] == ["./workflows/deliver.js", "./workflows/team-build.js"]


@pytest.mark.req("TB-20")
def test_tb20_helpers_and_tests_use_mjs() -> None:
    names = {p.name for p in (ROOT / "workflows").iterdir()}
    assert {"stop.mjs", "stop.test.mjs", "drift.mjs", "drift.test.mjs", "team-build.test.mjs"} <= names
    assert "stop.js" not in names


@pytest.mark.req("TB-21")
@pytest.mark.parametrize("name", [*sorted(ROLES), "role-team"])
def test_tb21_each_new_agent_and_mode_has_an_eval_case(name: str) -> None:
    case = ROOT / "evals" / f"{name}-trigger"
    assert (case / "prompt.md").is_file()
    graders = "".join(g.read_text(encoding="utf-8") for g in (case / "graders").glob("*.md"))
    assert (name if name != "role-team" else "team-run") in graders


@pytest.mark.req("TB-21")
def test_tb21_readme_lists_teams_workflows_and_shared_agents() -> None:
    body = text("README.md")
    assert "2 teams" in body
    assert "3 workflow files" in body
    for shared in ("reg-check:compliance-officer", "house-rules:reviewer", "house-rules:tester"):
        assert shared in body
    assert "workflows/team-build.js" in body


@pytest.mark.req("TB-30")
@pytest.mark.parametrize("name", ["orchestrator", "developer", "document-author", "qa"])
def test_tb30_card_says_how_to_act_on_a_plan_change(name: str) -> None:
    assert "PLAN-CHANGES.md" in text(f"agents/{name}.md")


@pytest.mark.req("TB-30")
@pytest.mark.parametrize("name", ["product-manager", "engineering-manager"])
def test_tb30_manager_replans_only_affected_tasks(name: str) -> None:
    assert "For a replan" in text(f"agents/{name}.md")


@pytest.mark.req("TB-30")
def test_tb30_solo_mode_checks_for_a_change_and_the_replan_eval_exists() -> None:
    skill = text("skills/team-run/SKILL.md")
    assert "look for a change" in skill
    assert "after a replan" in skill
    grader = text("evals/replan-trigger/graders/uses-agent.md")
    assert "orchestrator" in grader
