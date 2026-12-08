"""Outcome tests for the acceptance status: trace plus approval of each acceptance intent. pii-scan: synthetic"""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_worklog import acceptance
from devkit_worklog.config import DEFAULTS

REQS = """# Requirements

| ID | Requirement | Done when | Verify |
|---|---|---|---|
| AB-M1 | Read input | loads | test |
| AB-M2 | Score it | counts | test |
| AB-S1 | Page | shown | test |
| AB-M3 | Not built | none | test |
"""
TESTS = 'import pytest\npytestmark = [pytest.mark.req("AB-M1"), pytest.mark.req("AB-M2"), pytest.mark.req("AB-S1")]\n'
APPROVED = "{id: %s, approved_by: tester, approved_on: '2026-12-08'}"
OPEN = "{id: %s, approved_by: '', approved_on: ''}"


def acceptance_file(approved: set[str]) -> str:
    ids = ("AB-M1", "AB-M2", "AB-S1", "AB-M3")
    rows = "".join(f"  - {(APPROVED if i in approved else OPEN) % i}\n" for i in ids)
    return "requirements:\n" + rows


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["app"]\n')
    (tmp_path / "app/spec").mkdir(parents=True)
    (tmp_path / "app/spec/2-requirements.md").write_text(REQS)
    (tmp_path / "app/test_x.py").write_text(TESTS)
    return tmp_path


def put(repo: Path, text: str) -> None:
    (repo / "app/spec/acceptance.yaml").write_text(text)


def run(repo: Path, *extra: str) -> int:
    return acceptance.main(["--app", "app", *extra], root=repo)


@pytest.mark.req("WL-04")
def test_default_acceptance_path_has_the_app_placeholder() -> None:
    assert DEFAULTS["acceptance"] == "{app}/spec/acceptance.yaml"


@pytest.mark.req("WL-04")
def test_acceptance_path_comes_from_devkit_toml(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "devkit.toml").write_text('[project]\napps = ["app"]\n[worklog]\nacceptance = "{app}/intent.yaml"\n')
    (repo / "app/intent.yaml").write_text(acceptance_file({"AB-M1", "AB-M2", "AB-S1"}))
    assert run(repo, "--strict") == 0
    assert "intent not approved |" not in capsys.readouterr().out


@pytest.mark.req("WL-05")
def test_status_comes_from_the_trace_in_process(
    repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", "")
    put(repo, acceptance_file({"AB-M1"}))
    assert run(repo) == 0
    out = capsys.readouterr().out
    assert "| AB-M1 | test | 1 | - | traced |" in out
    assert "| AB-M3 | test | 0 | - | not built |" in out


@pytest.mark.req("WL-06")
def test_traced_id_without_approval_shows_intent_not_approved(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    put(repo, acceptance_file({"AB-M2"}))
    run(repo)
    out = capsys.readouterr().out
    assert "| AB-M1 | test | 1 | - | intent not approved |" in out
    assert "| AB-M2 | test | 1 | - | traced |" in out
    assert "Intent not approved: 2 (Must: 1)" in out


@pytest.mark.req("WL-06")
def test_one_approved_field_is_not_enough(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    put(repo, "requirements:\n  - {id: AB-M1, approved_by: tester, approved_on: ''}\n")
    run(repo)
    assert "| AB-M1 | test | 1 | - | intent not approved |" in capsys.readouterr().out


@pytest.mark.req("WL-06")
def test_must_marker_comes_from_devkit_toml(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "devkit.toml").write_text('[project]\napps = ["app"]\n[worklog]\nmust_marker = "-S"\n')
    put(repo, acceptance_file({"AB-M1", "AB-M2"}))
    run(repo)
    assert "Intent not approved: 1 (Must: 1)" in capsys.readouterr().out


@pytest.mark.req("WL-07")
def test_default_run_warns_and_exits_0(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    put(repo, acceptance_file(set()))
    assert run(repo) == 0
    assert "intent not approved" in capsys.readouterr().out


@pytest.mark.req("WL-07")
def test_strict_exits_1_for_one_unapproved_must(repo: Path) -> None:
    put(repo, acceptance_file({"AB-M2", "AB-S1"}))
    assert run(repo, "--strict") == acceptance.EXIT_UNAPPROVED


@pytest.mark.req("WL-07")
def test_strict_exits_0_when_each_traced_must_is_approved(repo: Path) -> None:
    put(repo, acceptance_file({"AB-M1", "AB-M2"}))
    assert run(repo, "--strict") == acceptance.EXIT_OK


@pytest.mark.req("WL-07")
def test_bad_yaml_exits_2(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    put(repo, "requirements: [unclosed\n")
    assert run(repo) == acceptance.EXIT_ERROR
    assert "acceptance" in capsys.readouterr().err


@pytest.mark.req("WL-07")
def test_missing_file_counts_as_no_approval(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(repo) == 0
    assert run(repo, "--strict") == acceptance.EXIT_UNAPPROVED
    assert "Intent not approved: 3 (Must: 2)" in capsys.readouterr().out


@pytest.mark.req("WL-07")
def test_unknown_app_exits_2(repo: Path) -> None:
    assert acceptance.main(["--app", "other"], root=repo) == acceptance.EXIT_ERROR
