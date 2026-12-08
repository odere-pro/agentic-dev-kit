"""Commit checker details: prose labels, more third-person verbs and the words of the subject."""

from __future__ import annotations

import pytest

from devkit_lints import ste_commit

pytestmark = pytest.mark.req("HR-14")


def _found(text: str) -> set[tuple[int, str]]:
    return {(f.line, f.kind) for f in ste_commit.check_message(text)}


def test_a_note_paragraph_is_prose_and_not_a_trailer() -> None:
    text = "fix: add a range check\n\nThe check reads it.\n\nNote: You should read the log.\n"

    assert _found(text) == {(5, "modal-verb")}


def test_real_trailers_are_still_skipped() -> None:
    text = "fix: add a range check\n\nThe check reads it.\n\nRefs: you should not see this\nReviewed-by: Dev One\n"

    assert _found(text) == set()


@pytest.mark.parametrize("verb", ["creates", "deletes", "improves", "implements", "handles", "prevents"])
def test_more_third_person_verbs_fail_the_mood_check(verb: str) -> None:
    assert _found(f"fix: {verb} the range check\n") == {(1, "subject-mood")}


def test_subject_words_are_checked_for_modal_verbs_and_contractions() -> None:
    assert _found("fix: add a check that should run, e.g. at night\n") == {(1, "modal-verb"), (1, "latin-abbreviation")}
    assert _found("fix: don't read the old file\n") == {(1, "contraction")}


def test_subject_type_and_scope_are_not_checked_as_words() -> None:
    assert _found("feat(etc): add a range check\n") == set()
