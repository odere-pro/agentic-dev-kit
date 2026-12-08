"""RC-07: the regulation profile has closed fields, and a field without evidence counts as unknown."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.profile import UNKNOWN, ProfileError, load_profile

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
