from __future__ import annotations

import pytest

from devkit_context.finding import FAIL, Finding


@pytest.mark.req("FM-01")
def test_frontmatter_finding_prints_the_path_and_the_code() -> None:
    finding = Finding("docs/a.md", "FB-01", FAIL, "no block")
    assert str(finding) == "docs/a.md: FB-01 no block"
    assert finding.as_dict() == {"path": "docs/a.md", "code": "FB-01", "status": "FAIL", "message": "no block"}
