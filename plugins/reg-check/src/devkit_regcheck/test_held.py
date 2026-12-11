"""RC-16 to RC-18: the router reads a second field for ehds, nis2 and iec-62366."""

from __future__ import annotations

import pytest

from devkit_regcheck.profile import Profile
from devkit_regcheck.router import Route, route_profile

EVIDENCE = "app/spec/README.md:3"


def _marks(**values: object) -> dict[str, Route]:
    fields = {name: {"value": value, "evidence": EVIDENCE} for name, value in {"domain": "medical", **values}.items()}
    profile = Profile.model_validate({"schema": "regulation-profile", "version": 1, "fields": fields})
    return {r.label: r for r in route_profile(profile)}


@pytest.mark.req("RC-16")
def test_ehds_limited_for_a_feature_inside_an_ehr_without_medical_purpose() -> None:
    assert _marks(inside_ehr=True, medical_purpose=False)["ehds"].mark == "limited"


@pytest.mark.req("RC-16")
def test_ehds_applies_for_an_ehr_system_with_medical_purpose() -> None:
    assert _marks(inside_ehr=True, medical_purpose=True)["ehds"].mark == "applies"


@pytest.mark.req("RC-16")
def test_ehds_not_now_outside_an_ehr() -> None:
    assert _marks(inside_ehr=False, medical_purpose=True)["ehds"].mark == "not now"


@pytest.mark.req("RC-16")
def test_ehds_unknown_medical_purpose_inside_an_ehr_applies() -> None:
    row = _marks(inside_ehr=True)["ehds"]
    assert row.mark == "applies" and "medical_purpose" in row.reason


@pytest.mark.req("RC-17")
def test_nis2_not_now_for_a_non_supplier() -> None:
    assert _marks(essential_supplier=False)["nis2"].mark == "not now"


@pytest.mark.req("RC-17")
def test_nis2_applies_for_a_supplier_with_an_incident_signal() -> None:
    assert _marks(essential_supplier=True, incident_signal=True)["nis2"].mark == "applies"


@pytest.mark.req("RC-17")
def test_nis2_limited_for_a_supplier_without_an_incident_signal() -> None:
    assert _marks(essential_supplier=True, incident_signal=False)["nis2"].mark == "limited"


@pytest.mark.req("RC-17")
def test_nis2_incident_signal_is_a_closed_profile_field() -> None:
    assert "incident_signal" in Profile().resolved()
    assert "incident_signal" in open_profile_doc()


def open_profile_doc() -> str:
    from devkit_regcheck import skills

    return (skills.SKILLS / "reg-router/references/profile.md").read_text(encoding="utf-8")


@pytest.mark.req("RC-18")
def test_iec_62366_applies_for_a_clinician_user_without_medical_purpose() -> None:
    assert _marks(user_type="clinician", medical_purpose=False)["iec-62366"].mark == "applies"


@pytest.mark.req("RC-18")
def test_iec_62366_keeps_the_scope_rule_for_other_users() -> None:
    assert _marks(user_type="patient", medical_purpose=False)["iec-62366"].mark == "if scope changes"
    assert _marks(user_type="staff", medical_purpose=True)["iec-62366"].mark == "applies"
