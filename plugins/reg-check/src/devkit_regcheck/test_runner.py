from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck.config import Config
from devkit_regcheck.runner import check_app

APP = "app"


@pytest.mark.req("R5-S2")
def test_an_undeclared_document_is_skipped_and_named(repo: Path) -> None:
    found = check_app(Config.for_root(repo), APP, "nis2x")
    assert [(f.status, f.detail) for f in found] == [("SKIP", f"nis2x not declared for {APP}")]


@pytest.mark.req("R5-S2")
def test_a_missing_regulations_file_is_one_case_failure(repo: Path) -> None:
    (repo / APP / "spec/regulations.yaml").unlink()
    found = check_app(Config.for_root(repo), APP, "all")
    assert [(f.rule, f.status) for f in found] == [("CASE-01", "FAIL")]


@pytest.mark.req("R5-S2")
def test_all_runs_each_declared_document(repo: Path) -> None:
    found = check_app(Config.for_root(repo), APP, "all")
    assert {f.rule.split("-")[0] for f in found} >= {"GDPR", "PDL"}
