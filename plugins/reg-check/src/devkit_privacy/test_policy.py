# pii-scan: synthetic
from __future__ import annotations

from pathlib import Path

import pytest

from devkit_privacy.pnr import with_check_digit
from devkit_privacy.policy import MAX_FILE_BYTES, Policy

pytestmark = pytest.mark.req("PII-SCAN")
EMAIL = "a.person" + "@example.se"
PHONE = "070-123 " + "45 67"


@pytest.mark.parametrize(
    ("place", "allowed"),
    [
        ("data/synthetic/x.txt", True),
        ("app/tests/fixtures/deep/x.txt", True),
        ("tests/fixtures", True),
        ("src/x.md", False),
        ("data/x/synthetic/x.txt", False),
        ("x.md", False),
    ],
)
def test_default_allowed_places(tmp_path: Path, place: str, allowed: bool) -> None:
    assert Policy.for_root(tmp_path).allowed_path(Path(place)) is allowed


def test_allowed_folders_above_the_project_root_do_not_allow_project_files(tmp_path: Path) -> None:
    root = tmp_path / "tests/fixtures/proj"
    root.mkdir(parents=True)
    policy = Policy.for_root(root)
    assert not policy.allowed_path(root / "src/x.md")
    assert policy.allowed_path(root / "data/synthetic/x.md")


def test_config_replaces_the_allowed_folders_and_the_allowlist(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[privacy]\nallowed_dirs = [["docs", "samples"]]\nallowlist = "allow.txt"\n')
    (tmp_path / "allow.txt").write_text(f"{EMAIL}\n")
    policy = Policy.for_root(tmp_path)
    assert policy.allowed_path(Path("docs/samples/a.md"))
    assert not policy.allowed_path(Path("data/synthetic/a.md"))
    assert policy.kinds_in(f"mail {EMAIL}, call {PHONE}") == ["phone"]


def test_comments_and_blank_lines_in_the_allowlist_allow_nothing(tmp_path: Path) -> None:
    (tmp_path / ".pii-allowlist").write_text(f"# contacts\n\n# {EMAIL}\n")
    assert Policy.for_root(tmp_path).kinds_in(f"# {EMAIL}") == ["email"]


def test_an_allowlisted_word_between_two_numbers_does_not_join_them(tmp_path: Path) -> None:
    number = with_check_digit("811218987")
    (tmp_path / ".pii-allowlist").write_text("ORDER-X\n")
    policy = Policy.for_root(tmp_path)
    found = [policy.kinds_in(f"{number[:6]}{gap}ORDER-X{gap}{number[6:]}") for gap in ("", " ")]
    assert found == [[], []]


def test_pii_glued_to_an_allowlisted_string_is_still_found(tmp_path: Path) -> None:
    (tmp_path / ".pii-allowlist").write_text(f"{EMAIL}\n")
    assert Policy.for_root(tmp_path).kinds_in(f"{EMAIL}{PHONE}") == ["phone"]


def test_marker_after_the_third_line_does_not_exempt_text(tmp_path: Path) -> None:
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in(f"a\nb\npii-scan: synthetic\n{EMAIL}") == []
    assert policy.kinds_in(f"a\nb\nc\npii-scan: synthetic\n{EMAIL}") == ["email"]


def test_kinds_in_file_reports_kinds_outside_allowed_places(tmp_path: Path) -> None:
    (tmp_path / "data/synthetic").mkdir(parents=True)
    (tmp_path / "data/synthetic/a.txt").write_text(f"{EMAIL}\n")
    (tmp_path / "notes.txt").write_text(f"{EMAIL}\n{PHONE}\n")
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "notes.txt") == ["email", "phone"]
    assert policy.kinds_in_file(tmp_path / "data/synthetic/a.txt") == []


def test_kinds_in_file_skips_missing_and_binary_files(tmp_path: Path) -> None:
    (tmp_path / "blob.txt").write_bytes(b"\xff\xfe" + EMAIL.encode())
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "missing.txt") == []
    assert policy.kinds_in_file(tmp_path / "blob.txt") == []


def test_kinds_in_file_reads_up_to_the_size_limit(tmp_path: Path) -> None:
    body = f"{EMAIL}\n"
    (tmp_path / "limit.txt").write_text(body + " " * (MAX_FILE_BYTES - len(body)))
    (tmp_path / "over.txt").write_text(body + " " * (MAX_FILE_BYTES - len(body) + 1))
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "limit.txt") == ["email"]
    assert policy.kinds_in_file(tmp_path / "over.txt") == []


IBAN = "SE45 5000 0000 " + "0583 9825 7466"
CARD = "4111 1111 " + "1111 1111"


def test_bank_kinds_count_by_default(tmp_path: Path) -> None:
    text = f"iban {IBAN}, card {CARD}, account no. 1234-5 " + "123 456 789"
    assert Policy.for_root(tmp_path).kinds_in(text) == ["account", "card", "iban"]


def test_config_kinds_choose_which_kinds_count(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[privacy]\nkinds = ["email", "iban"]\n')
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in(f"{EMAIL}, {PHONE}, {IBAN}, {CARD}") == ["email", "iban"]


@pytest.mark.parametrize("kinds", ['["iban", "bogus"]', '"iban"', "[]"])
def test_config_kinds_with_an_unknown_kind_or_no_list_stop_the_policy(tmp_path: Path, kinds: str) -> None:
    (tmp_path / "devkit.toml").write_text(f"[privacy]\nkinds = {kinds}\n")
    with pytest.raises(ValueError, match="kinds"):
        Policy.for_root(tmp_path)


@pytest.mark.req("PII-SCAN")
def test_allowed_paths_take_glob_patterns_and_single_root_files(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[privacy]\nallowed_paths = ["uv.lock", "tests/**/test_*.py", "samples/*"]\n')
    policy = Policy.for_root(tmp_path)
    for allowed in ("uv.lock", "tests/unit/deep/test_a.py", "samples/x/y.csv", str(tmp_path / "uv.lock")):
        assert policy.allowed_path(Path(allowed)), allowed
    for denied in ("src/uv.lock", "tests/helpers.py", "src/samples/x.csv"):
        assert not policy.allowed_path(Path(denied)), denied
    assert policy.allowed_path(Path("data/synthetic/a.txt"))


@pytest.mark.req("PII-SCAN")
def test_allowed_paths_that_are_not_a_list_of_text_stop_the_policy(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[privacy]\nallowed_paths = "uv.lock"\n')
    with pytest.raises(ValueError, match="allowed_paths"):
        Policy.for_root(tmp_path)
