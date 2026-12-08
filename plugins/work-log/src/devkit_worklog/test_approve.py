"""Outcome tests for the approval tool: a person approves acceptance intent in a terminal; an agent cannot."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

from devkit_worklog import approve
from devkit_worklog.acceptance import load_approved_ids

pytestmark = pytest.mark.req("WL-08")

APP = "demo-app"
DAY = "2026-12-08"
FILE = (
    "# Acceptance intent per requirement. A person fills approved_by and approved_on; no agent does.\n"
    "requirements:\n"
    "  - {id: AB-M1, given: g1, when: w1, then: t1, approved_by: '', approved_on: ''}\n"
    "  - {id: AB-M2, given: g2, when: w2, then: t2, approved_by: '', approved_on: ''}\n"
    "  - {id: AB-M3, given: g3, when: w3, then: t3, approved_by: tester, approved_on: '2026-12-01'}\n"
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "devkit.toml").write_text(f'[project]\napps = ["{APP}"]\n')
    spec = tmp_path / APP / "spec"
    spec.mkdir(parents=True)
    (spec / "acceptance.yaml").write_text(FILE, encoding="utf-8")
    return tmp_path


def answers(*keys: str) -> Iterator[str]:
    return iter(keys)


def run(root: Path, keys: Iterator[str], *, tty: bool = True, extra: list[str] | None = None) -> int:
    return approve.main(
        ["--app", APP, *(extra or [])],
        root=root,
        is_tty=lambda: tty,
        ask=lambda _prompt: next(keys),
        today=lambda: DAY,
    )


def path_of(root: Path) -> Path:
    return root / APP / "spec" / "acceptance.yaml"


def entries(root: Path) -> list[dict[str, str]]:
    return list(yaml.safe_load(path_of(root).read_text(encoding="utf-8"))["requirements"])


def test_refuses_without_a_terminal_and_changes_nothing(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(root, answers(), tty=False) == approve.EXIT_NO_PERSON
    assert path_of(root).read_text(encoding="utf-8") == FILE
    assert "a person" in capsys.readouterr().err


def test_approve_and_skip_fill_only_the_approved_entry(root: Path) -> None:
    assert run(root, answers("a", "s")) == approve.EXIT_OK
    by_id = {e["id"]: e for e in entries(root)}
    assert (by_id["AB-M1"]["approved_by"], by_id["AB-M1"]["approved_on"]) == ("tester", DAY)
    assert (by_id["AB-M2"]["approved_by"], by_id["AB-M2"]["approved_on"]) == ("", "")


def test_only_pending_entries_are_asked(root: Path) -> None:
    asked: list[str] = []
    keys = answers("a", "a")

    def record(prompt: str) -> str:
        asked.append(prompt)
        return next(keys)

    approve.main(["--app", APP], root=root, is_tty=lambda: True, ask=record, today=lambda: DAY)
    assert len(asked) == 2
    assert {e["id"]: e["approved_on"] for e in entries(root)}["AB-M3"] == "2026-12-01"


def test_quit_keeps_the_answers_given_before_it(root: Path) -> None:
    assert run(root, answers("a", "q")) == approve.EXIT_OK
    assert load_approved_ids(path_of(root)) == {"AB-M1", "AB-M3"}


def test_unknown_key_asks_again(root: Path) -> None:
    assert run(root, answers("x", "a", "s")) == approve.EXIT_OK
    assert load_approved_ids(path_of(root)) == {"AB-M1", "AB-M3"}


@pytest.mark.parametrize("role", ["tester", "owner", "tech lead"])
def test_each_role_sets_approved_by(root: Path, role: str) -> None:
    run(root, answers("a", "s"), extra=["--role", role])
    assert entries(root)[0]["approved_by"] == role


def test_unknown_role_is_refused(root: Path) -> None:
    assert run(root, answers(), extra=["--role", "Anna"]) == approve.EXIT_ERROR
    assert path_of(root).read_text(encoding="utf-8") == FILE


def test_file_keeps_its_header_and_fields_after_a_write(root: Path) -> None:
    run(root, answers("a", "a"))
    assert path_of(root).read_text(encoding="utf-8").startswith("# Acceptance intent per requirement.")
    assert all(set(e) == {"id", "given", "when", "then", "approved_by", "approved_on"} for e in entries(root))


def test_missing_file_exits_with_error(tmp_path: Path) -> None:
    assert run(tmp_path, answers()) == approve.EXIT_ERROR


def test_bad_yaml_exits_with_error_and_changes_nothing(root: Path) -> None:
    path_of(root).write_text("requirements: [unclosed\n", encoding="utf-8")
    assert run(root, answers()) == approve.EXIT_ERROR
    assert path_of(root).read_text(encoding="utf-8") == "requirements: [unclosed\n"


def test_nothing_pending_says_so_and_exits_ok(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(root, answers("a", "a"))
    assert run(root, answers()) == approve.EXIT_OK
    assert "0 pending" in capsys.readouterr().out


def test_all_option_not_approved_clears_an_earlier_approval(root: Path) -> None:
    assert run(root, answers("a", "s", "n"), extra=["--all"]) == approve.EXIT_OK
    assert load_approved_ids(path_of(root)) == {"AB-M1"}
    assert {e["id"]: e["approved_by"] for e in entries(root)}["AB-M3"] == ""


def test_all_option_skip_keeps_an_earlier_approval(root: Path) -> None:
    run(root, answers("s", "s", "s"), extra=["--all"])
    assert load_approved_ids(path_of(root)) == {"AB-M3"}


def test_not_approved_ids_are_listed_at_the_end(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(root, answers("n", "a")) == approve.EXIT_OK
    out = capsys.readouterr().out
    assert "1 not approved" in out
    assert "not approved: AB-M1" in out
    assert load_approved_ids(path_of(root)) == {"AB-M2", "AB-M3"}


def test_all_option_shows_the_current_approval(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(root, answers("s", "s", "q"), extra=["--all"])
    assert "now: approved by tester on 2026-12-01" in capsys.readouterr().out


def test_acceptance_path_comes_from_devkit_toml(root: Path) -> None:
    (root / "devkit.toml").write_text(f'[project]\napps = ["{APP}"]\n[worklog]\nacceptance = "{{app}}/intent.yaml"\n')
    (root / APP / "intent.yaml").write_text(FILE, encoding="utf-8")
    assert run(root, answers("a", "a")) == approve.EXIT_OK
    assert load_approved_ids(root / APP / "intent.yaml") == {"AB-M1", "AB-M2", "AB-M3"}
    assert path_of(root).read_text(encoding="utf-8") == FILE
