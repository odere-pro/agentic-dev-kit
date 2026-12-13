from __future__ import annotations

from pathlib import Path

import pytest

from devkit_privacy import scan

ROOT = Path(__file__).resolve().parents[4]
EXAMPLE = ROOT / "plugins/pii-guard/skills/check-privacy/examples/scan.md"


@pytest.mark.req("PII-SCAN")
def test_scan_example_equals_the_output_on_this_repo(capsys: pytest.CaptureFixture[str]) -> None:
    code = scan.main(["--root", str(ROOT)])
    output = capsys.readouterr().out.rstrip("\n")
    text = EXAMPLE.read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
