from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.profile import UNKNOWN, ProfileError, check_evidence, load_profile

PROFILES = Path(__file__).resolve().parents[2] / "tests/fixtures/profiles"


@pytest.mark.req("RC-07")
def test_a_field_with_evidence_keeps_its_value() -> None:
    values = load_profile(PROFILES / "cloud.yaml").resolved()
    assert values["model_route"] == "cloud_fallback"
    assert values["health_data"] is True
    assert values["medical_purpose"] is False


@pytest.mark.req("RC-07")
def test_a_field_without_evidence_counts_as_unknown() -> None:
    values = load_profile(PROFILES / "no_evidence.yaml").resolved()
    assert values["personal_data"] == UNKNOWN
    assert values["health_data"] == UNKNOWN
    assert values["uses_model"] is False


@pytest.mark.req("RC-07")
def test_a_field_missing_from_the_file_counts_as_unknown() -> None:
    values = load_profile(PROFILES / "no_evidence.yaml").resolved()
    assert values["sweden"] == UNKNOWN
    assert values["inside_ehr"] == UNKNOWN


@pytest.mark.req("RC-07")
def test_an_unknown_field_name_is_rejected_and_named() -> None:
    with pytest.raises(ProfileError, match="shoe_size"):
        load_profile(PROFILES / "bad_field.yaml")


@pytest.mark.req("RC-07")
def test_a_value_outside_the_closed_list_is_rejected_and_named() -> None:
    with pytest.raises(ProfileError, match="model_route"):
        load_profile(PROFILES / "bad_value.yaml")


@pytest.mark.req("RC-07")
def test_evidence_must_have_the_file_line_shape() -> None:
    with pytest.raises(ProfileError, match="uses_model"):
        load_profile(PROFILES / "bad_evidence.yaml")


@pytest.mark.req("RC-07")
def test_a_missing_file_is_an_error() -> None:
    with pytest.raises(ProfileError, match="not found"):
        load_profile(PROFILES / "nope.yaml")


@pytest.mark.req("RC-07")
def test_a_file_that_is_not_a_mapping_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "p.yaml"
    path.write_text("- a\n- b\n")
    with pytest.raises(ProfileError, match="mapping"):
        load_profile(path)


def _profile(tmp_path: Path, **evidence: str) -> Path:
    rows = "".join(f'  {name}: {{value: true, evidence: "{cite}"}}\n' for name, cite in evidence.items())
    path = tmp_path / "p.yaml"
    path.write_text(f"schema: regulation-profile\nversion: 1\nfields:\n{rows}")
    return path


@pytest.mark.req("R5-S3")
def test_evidence_that_names_a_real_line_is_kept(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("one\ntwo\n")
    checked, notes = check_evidence(load_profile(_profile(tmp_path, uses_model="a.md:2")), tmp_path)
    assert notes == []
    assert checked.resolved()["uses_model"] is True


@pytest.mark.req("R5-S3")
def test_evidence_in_a_missing_file_makes_the_field_unknown(tmp_path: Path) -> None:
    checked, notes = check_evidence(load_profile(_profile(tmp_path, uses_model="gone.md:1")), tmp_path)
    assert notes == ["evidence not found: uses_model gone.md:1"]
    assert checked.resolved()["uses_model"] == UNKNOWN


@pytest.mark.req("R5-S3")
def test_evidence_past_the_last_line_makes_the_field_unknown(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("one\ntwo\n")
    checked, notes = check_evidence(load_profile(_profile(tmp_path, sweden="a.md:3")), tmp_path)
    assert notes == ["evidence not found: sweden a.md:3"]
    assert checked.resolved()["sweden"] == UNKNOWN


@pytest.mark.req("R5-S3")
def test_evidence_line_zero_and_a_path_outside_the_root_are_not_found(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.md").write_text("one\n")
    (tmp_path / "outside.md").write_text("one\n")
    profile = load_profile(_profile(tmp_path, sweden="a.md:0", uses_model="../outside.md:1"))
    _, notes = check_evidence(profile, root)
    assert notes == ["evidence not found: sweden a.md:0", "evidence not found: uses_model ../outside.md:1"]


@pytest.mark.req("R5-S3")
def test_a_field_without_evidence_gives_no_note(tmp_path: Path) -> None:
    _, notes = check_evidence(load_profile(_profile(tmp_path, uses_model="")), tmp_path)
    assert notes == []
