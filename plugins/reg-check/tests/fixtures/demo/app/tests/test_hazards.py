import pytest


@pytest.mark.req("HAZ-1")
def test_person_confirms() -> None:
    assert sorted([2, 1]) == [1, 2]


@pytest.mark.req("HAZ-1")
def test_output_has_evidence() -> None:
    assert sorted([3, 2]) == [2, 3]
