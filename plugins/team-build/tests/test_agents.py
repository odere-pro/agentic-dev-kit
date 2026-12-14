import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
AGENTS = {"orchestrator": "sonnet", "designer": "opus", "worker": "sonnet", "collector": "haiku"}
EVAL_NAMES = [*AGENTS, "team-run"]
BANNED = (
    "referral" + "-check",
    "ticket" + "-radar",
    "ref" + "check",
    "case" + "shared",
    "c" + "gm",
    "ac" + "me",
    "re" + "hearsal",
)
CASE_WORDS = re.compile("|".join(BANNED) + r"|\b[RT]-M\d+", re.I)
ATTRIBUTION = re.compile(r"co-authored-by|generated with", re.I)


def front(path: Path) -> dict[str, object]:
    data = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
    assert isinstance(data, dict)
    return data


def tools(path: Path) -> set[str]:
    return {t.strip() for t in str(front(path)["tools"]).split(",")}


@pytest.mark.req("TB-01")
@pytest.mark.parametrize("name,model", sorted(AGENTS.items()))
def test_tb01_agent_sets_its_model(name: str, model: str) -> None:
    fm = front(ROOT / "agents" / f"{name}.md")
    assert fm["name"] == name
    assert fm["model"] == model


@pytest.mark.req("TB-01")
def test_tb01_collector_has_no_write_or_edit_tool() -> None:
    assert not tools(ROOT / "agents/collector.md") & {"Write", "Edit", "NotebookEdit"}


@pytest.mark.req("TB-02")
@pytest.mark.parametrize("name", sorted(AGENTS))
def test_tb02_agent_states_card_and_json_limits(name: str) -> None:
    text = (ROOT / "agents" / f"{name}.md").read_text(encoding="utf-8")
    assert "40 lines" in text
    assert "30 lines" in text


@pytest.mark.req("TB-39")
def test_tb39_team_run_defaults_to_team_mode() -> None:
    skill = ROOT / "skills/team-run/SKILL.md"
    assert "the default is team mode" in str(front(skill)["description"]).lower()
    assert "## Team mode (default)" in skill.read_text(encoding="utf-8")


@pytest.mark.req("TB-08")
@pytest.mark.parametrize("name", EVAL_NAMES)
def test_tb08_each_agent_and_skill_has_an_eval_case(name: str) -> None:
    case = ROOT / "evals" / f"{name}-trigger"
    assert (case / "prompt.md").is_file()
    assert name in "".join(g.read_text(encoding="utf-8") for g in (case / "graders").glob("*.md"))


@pytest.mark.req("TB-08")
def test_tb08_manifest_names_the_plugin() -> None:
    manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "team-build"


@pytest.mark.req("TB-01")
def test_tb01_plugin_text_has_no_case_words_or_attribution() -> None:
    files = [p for p in ROOT.rglob("*") if p.is_file() and "tests" not in p.parts and p.suffix in {".md", ".json"}]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert not CASE_WORDS.search(text), path
        assert not ATTRIBUTION.search(text), path
