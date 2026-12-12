"""RC-28 and RC-29: the medical documents apply only when the profile sets `domain: medical`."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck import skills
from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx, load_declared, run_rules
from devkit_regcheck.profile import Profile
from devkit_regcheck.router import LATER, Route, route_profile
from devkit_regcheck.rules import ai_act

EVIDENCE = "app/spec/README.md:3"
MEDICAL = ("pdl", "mdr", "ehds", "hslf-fs", "osl", "iec-62304", "iso-14971", "iec-62366")
GENERAL = ("gdpr", "ai-act", "nis2", "owasp-llm")


def _marks(**values: object) -> dict[str, Route]:
    fields = {name: {"value": value, "evidence": EVIDENCE} for name, value in values.items()}
    profile = Profile.model_validate({"schema": "regulation-profile", "version": 1, "fields": fields})
    return {r.label: r for r in route_profile(profile)}


@pytest.mark.req("RC-28")
def test_a_general_domain_leaves_every_medical_document_out() -> None:
    marks = _marks(domain="general", health_data=True, medical_purpose=True, sweden=True, inside_ehr=True)
    for doc in MEDICAL:
        assert marks[doc].mark == LATER
        assert "domain" in marks[doc].reason


@pytest.mark.req("RC-28")
def test_an_unknown_domain_leaves_every_medical_document_out() -> None:
    marks = _marks()
    for doc in MEDICAL:
        assert marks[doc].mark == LATER
        assert "domain" in marks[doc].reason


@pytest.mark.req("RC-28")
def test_a_medical_domain_runs_the_usual_rules() -> None:
    marks = _marks(domain="medical")
    for doc in MEDICAL:
        assert marks[doc].mark == "applies"


@pytest.mark.req("RC-28")
def test_the_domain_does_not_change_the_general_documents() -> None:
    general = _marks(domain="general", personal_data=True, uses_model=True, essential_supplier=True)
    medical = _marks(domain="medical", personal_data=True, uses_model=True, essential_supplier=True)
    for doc in GENERAL:
        assert general[doc].mark == medical[doc].mark == "applies"


@pytest.mark.req("RC-28")
def test_the_profile_rejects_a_domain_outside_the_closed_list() -> None:
    with pytest.raises(ValueError, match="domain"):
        _marks(domain="banking")


@pytest.mark.req("RC-29")
def test_each_medical_skill_says_it_is_for_the_medical_domain_only() -> None:
    for doc in MEDICAL:
        assert "medical domain only" in skills.render(doc).lower()
    for doc in GENERAL:
        assert "medical domain" not in skills.render(doc).lower()


@pytest.mark.req("RC-29")
def test_the_router_skill_lists_domain_for_each_medical_row() -> None:
    rows = {line.split("|")[1].strip(): line for line in skills.render_router().splitlines() if line.startswith("| ")}
    for doc in MEDICAL:
        assert "domain" in rows[doc].split("|")[3]
    for doc in GENERAL:
        assert "domain" not in rows[doc].split("|")[3]


@pytest.mark.req("RC-30")
@pytest.mark.parametrize(
    ("readme", "status"),
    [
        ("This tool is not a payment service.\n", "PASS"),
        ("It does not store files.\n", "PASS"),
        ("A fast tool.\n", "WARN"),
    ],
)
def test_the_ai_act_limit_rule_accepts_a_limit_in_any_domain(repo: Path, readme: str, status: str) -> None:
    (repo / "app/spec/README.md").write_text(readme, encoding="utf-8")
    cfg = Config.for_root(repo)
    ctx = Ctx(cfg=cfg, app="app", declared=load_declared(cfg, "app") or {})
    found = [f.status for f in run_rules(ai_act.RULES, ctx) if f.rule == "AIA-06"]
    assert found == [status]
