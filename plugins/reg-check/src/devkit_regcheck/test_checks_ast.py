from __future__ import annotations

from pathlib import Path

import pytest

from devkit_regcheck import checks_ast
from devkit_regcheck.config import Config
from devkit_regcheck.core import Ctx

pytestmark = pytest.mark.req("SO-07")

CODE = '''"""A docstring that says approved."""
def call(client, name):
    client.create(model="m", tools=[])
    raise ValueError(f"bad {name}")
    label = "approved"
    try:
        pass
    finally:
        AuditWriter()
    AuditWriter()
'''


def _ctx(tmp_path: Path, code: str | None) -> Ctx:
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["app"]\n[regcheck]\naudit_call = "AuditWriter"\n')
    (tmp_path / "app/src").mkdir(parents=True)
    if code is not None:
        (tmp_path / "app/src/svc.py").write_text(code, encoding="utf-8")
        (tmp_path / "app/src/broken.py").write_text("def (:\n", encoding="utf-8")
    return Ctx(cfg=Config.for_root(tmp_path), app="app")


def _where(check: object, ctx: Ctx) -> list[str]:
    return [f"{f.status} {f.where}" for f in check(ctx)]  # type: ignore[operator]


def test_each_ast_check_points_at_the_line(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, CODE)
    assert _where(checks_ast.no_tool_arguments("R-1"), ctx) == ["FAIL app/src/svc.py:3"]
    assert _where(checks_ast.no_variable_in_raise_message("R-2"), ctx) == ["FAIL app/src/svc.py:4"]
    assert _where(checks_ast.no_status_claims("R-3"), ctx) == ["FAIL app/src/svc.py:5"]
    assert _where(checks_ast.audit_call_in_finally("R-4"), ctx) == ["FAIL app/src/svc.py:10"]


def test_the_audit_check_skips_an_app_with_no_code(tmp_path: Path) -> None:
    assert [f.status for f in checks_ast.audit_call_in_finally("R-4")(_ctx(tmp_path, None))] == ["SKIP"]
