# pii-scan: synthetic
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from devkit_privacy import check, scan

ROOT = Path(__file__).resolve().parents[4]
EXAMPLES = ROOT / "plugins/pii-guard/skills/check-privacy/examples"
PHONE = "070-123 " + "45 67"


@pytest.mark.req("PII-SCAN")
def test_scan_example_equals_the_output_on_this_repo(capsys: pytest.CaptureFixture[str]) -> None:
    code = scan.main(["--root", str(ROOT)])
    output = capsys.readouterr().out.rstrip("\n")
    text = (EXAMPLES / "scan.md").read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text


@pytest.mark.req("R5-S4")
def test_check_example_equals_the_output_on_a_small_fixture(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "devkit.toml").write_text("[project]\napps = []\n")
    (tmp_path / "doc.md").write_text(f"call {PHONE}\n")
    code = check.main(
        ["--root", str(tmp_path)], has_tool=lambda _n: False, has_module=lambda _n: False, find_regcheck=lambda: None
    )
    output = capsys.readouterr().out.rstrip("\n")
    text = (EXAMPLES / "check.md").read_text(encoding="utf-8")
    assert f"```text\n{output}\n```" in text
    assert f"Exit code: {code}." in text
