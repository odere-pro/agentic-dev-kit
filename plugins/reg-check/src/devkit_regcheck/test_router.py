from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from devkit_regcheck import skill_docs, skills
from devkit_regcheck.__main__ import main
from devkit_regcheck.core import REG_IDS
from devkit_regcheck.profile import load_profile
from devkit_regcheck.router import ART_LABEL, Route, route_profile

PROFILES = Path(__file__).resolve().parents[2] / "tests/fixtures/profiles"
APP = "app"


@pytest.fixture
def no_doc_render(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(skill_docs, "stale", lambda: [])


def _marks(profile: str) -> dict[str, Route]:
    return {r.label: r for r in route_profile(load_profile(PROFILES / profile))}


def _run(root: Path, *extra: str) -> int:
    return main(["route", "--root", str(root), "--app", APP, *extra])


@pytest.mark.req("RC-08")
def test_the_table_has_one_row_per_document_and_the_article_row() -> None:
    labels = [r.label for r in route_profile(load_profile(PROFILES / "cloud.yaml"))]
    assert labels == [*REG_IDS[:1], ART_LABEL, *REG_IDS[1:]]


@pytest.mark.req("RC-08")
def test_every_row_has_one_of_the_four_marks_and_a_reason() -> None:
    for name in ("cloud.yaml", "local_only.yaml", "no_model.yaml", "no_evidence.yaml"):
        for row in route_profile(load_profile(PROFILES / name)):
            assert row.mark in {"applies", "limited", "not now", "if scope changes"}
            assert row.reason


@pytest.mark.req("RC-08")
def test_unknown_fields_select_every_general_document() -> None:
    marks = {r.label: r.mark for r in route_profile(load_profile(PROFILES / "no_evidence.yaml"))}
    assert marks["gdpr"] == "applies"
    assert marks["owasp-llm"] == "not now"
    assert marks["nis2"] == "applies"
    assert marks["mdr"] == "if scope changes"


@pytest.mark.req("RC-08")
def test_the_reason_names_the_unknown_field() -> None:
    row = _marks("no_evidence.yaml")["nis2"]
    assert "essential_supplier" in row.reason
    assert "unknown" in row.reason


@pytest.mark.req("RC-08")
def test_a_profile_without_a_model_leaves_the_ai_documents_out() -> None:
    marks = {r.label: r.mark for r in route_profile(load_profile(PROFILES / "no_model.yaml"))}
    assert marks["ai-act"] == "not now"
    assert marks["owasp-llm"] == "not now"
    assert marks["gdpr"] == "not now"


@pytest.mark.req("RC-08")
def test_a_non_medical_purpose_marks_the_device_documents_for_scope_change() -> None:
    marks = {r.label: r.mark for r in route_profile(load_profile(PROFILES / "cloud.yaml"))}
    assert marks["mdr"] == "if scope changes"
    assert marks["iec-62304"] == "if scope changes"
    assert marks["gdpr"] == "applies"
    assert marks["pdl"] == "applies"


@pytest.mark.req("RC-10")
def test_a_cloud_fallback_marks_gdpr_articles_28_and_44_as_applies() -> None:
    assert _marks("cloud.yaml")[ART_LABEL].mark == "applies"
    assert ART_LABEL == "gdpr Art 28, 44"


@pytest.mark.req("RC-10")
def test_a_local_only_profile_marks_gdpr_articles_28_and_44_as_limited() -> None:
    assert _marks("local_only.yaml")[ART_LABEL].mark == "limited"


@pytest.mark.req("RC-09")
def test_route_prints_the_table_and_a_proposed_regulations_file(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo) == 0
    out = capsys.readouterr().out
    assert "gdpr Art 28, 44" in out
    assert "applies" in out
    proposed = yaml.safe_load(out.split("proposed regulations.yaml\n", 1)[1])
    assert {r["id"] for r in proposed["regulations"]} >= {"gdpr", "owasp-llm"}


@pytest.mark.req("RC-09")
def test_route_exits_1_when_an_applies_document_is_not_declared(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = repo / APP / "spec/regulations.yaml"
    data = yaml.safe_load(path.read_text())
    data["regulations"] = [r for r in data["regulations"] if r["id"] != "owasp-llm"]
    path.write_text(yaml.safe_dump(data))
    assert _run(repo) == 1
    assert "owasp-llm" in capsys.readouterr().out.split("missing:", 1)[1]


@pytest.mark.req("RC-09")
def test_route_never_removes_a_declared_document(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    profile = PROFILES / "no_model.yaml"
    assert _run(repo, "--profile", str(profile)) == 0
    out = capsys.readouterr().out
    proposed = yaml.safe_load(out.split("proposed regulations.yaml\n", 1)[1])
    assert {r["id"] for r in proposed["regulations"]} == set(REG_IDS)


@pytest.mark.req("RC-09")
def test_route_reads_the_profile_given_with_the_flag(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo, "--profile", str(PROFILES / "local_only.yaml")) == 0
    assert "limited" in capsys.readouterr().out


@pytest.mark.req("RC-09")
def test_route_exits_2_on_a_bad_profile_and_names_the_field(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo, "--profile", str(PROFILES / "bad_field.yaml")) == 2
    assert "shoe_size" in capsys.readouterr().out


@pytest.mark.req("RC-09")
def test_route_exits_2_when_the_named_profile_is_missing(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo, "--profile", str(PROFILES / "nope.yaml")) == 2
    assert "not found" in capsys.readouterr().out


@pytest.mark.req("RC-09")
def test_route_without_a_profile_file_treats_every_field_as_unknown(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / APP / "spec/regulation-profile.yaml").unlink()
    assert _run(repo) == 0
    out = capsys.readouterr().out
    assert "no profile file" in out
    assert "unknown" in out


@pytest.mark.req("RC-09")
def test_route_exits_2_for_an_unknown_app(repo: Path) -> None:
    assert main(["route", "--root", str(repo), "--app", "nope"]) == 2


@pytest.mark.req("RC-13")
def test_the_router_skill_matches_the_render(no_doc_render: None) -> None:
    assert (skills.SKILLS / "reg-router/SKILL.md").read_text(encoding="utf-8") == skills.render_router()
    assert "reg-router" not in skills.stale()


@pytest.mark.req("RC-13")
def test_the_router_skill_lists_every_document_and_never_claims_compliance() -> None:
    text = skills.render_router()
    for reg in REG_IDS:
        assert f"| {reg} |" in text
    assert not re.search(r"\b(is|are)\s+compliant", text.lower())


@pytest.mark.req("RC-13")
def test_drift_in_the_router_skill_gives_exit_1(
    no_doc_render: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    folder = tmp_path / "reg-router"
    folder.mkdir()
    (folder / "SKILL.md").write_text("old text\n")
    monkeypatch.setattr(skills, "SKILLS", tmp_path)
    monkeypatch.setattr(skills, "stale_regs", lambda: [])
    assert skills.main([]) == 1


def _profile_with_bad_cite(repo: Path) -> None:
    path = repo / APP / "spec/regulation-profile.yaml"
    text = path.read_text().replace('models.yaml:1"', 'models.yaml:99"')
    path.write_text(text)


@pytest.mark.req("R5-S3")
def test_route_prints_a_line_for_evidence_that_is_not_found(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _profile_with_bad_cite(repo)
    _run(repo)
    assert "evidence not found: uses_model models.yaml:99" in capsys.readouterr().out


@pytest.mark.req("R5-S3")
def test_route_treats_a_field_with_missing_evidence_as_unknown(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _profile_with_bad_cite(repo)
    _run(repo)
    out = capsys.readouterr().out
    assert any(line.startswith("ai-act") and "unknown: uses_model" in line for line in out.splitlines())


@pytest.mark.req("R5-S3")
def test_route_exits_1_when_missing_evidence_selects_an_undeclared_document(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _profile_with_bad_cite(repo)
    profile = repo / APP / "spec/regulation-profile.yaml"
    profile.write_text(profile.read_text().replace("uses_model: {value: true", "uses_model: {value: false"))
    path = repo / APP / "spec/regulations.yaml"
    data = yaml.safe_load(path.read_text())
    data["regulations"] = [r for r in data["regulations"] if r["id"] != "ai-act"]
    path.write_text(yaml.safe_dump(data))
    assert _run(repo) == 1
    assert "ai-act" in capsys.readouterr().out.split("missing:", 1)[1]


@pytest.mark.req("R5-S3")
def test_route_prints_no_evidence_line_when_every_citation_is_real(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(repo) == 0
    assert "evidence not found" not in capsys.readouterr().out
