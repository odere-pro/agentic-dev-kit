from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import ste_check

ROOT = Path(__file__).resolve().parents[4]
FAULTS = "plugins/house-rules/tests/fixtures/ste/faults.md"
EXAMPLE = ROOT / "plugins/house-rules/skills/ste/examples/checker.md"


@pytest.mark.req("HR-30")
def test_ste_example_equals_the_checker_output(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(ROOT)
    code = ste_check.main([FAULTS, "--profile", "runbook"])
    output = capsys.readouterr().out.rstrip("\n")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
