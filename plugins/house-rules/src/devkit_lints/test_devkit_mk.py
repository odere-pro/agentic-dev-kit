from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("R5-C3")

REPO = Path(__file__).resolve().parents[4]
OWN_GATE = frozenset({"check"})
NAMED = re.compile(r"(?:`|Bash\()make ([a-z][a-z-]*)")
TARGET = re.compile(r"^([a-z][a-z-]*):", re.M)


def _targets(path: Path) -> set[str]:
    return set(TARGET.findall(path.read_text(encoding="utf-8")))


def _named() -> set[str]:
    files = [*REPO.glob("plugins/*/skills/*/SKILL.md"), *REPO.glob("plugins/reg-check/src/devkit_regcheck/*.tmpl")]
    return {m for f in files for m in NAMED.findall(f.read_text(encoding="utf-8"))} - OWN_GATE


def test_skills_name_optional_make_targets() -> None:
    assert {"regcheck", "ste-check", "verify-changed", "privacy-check"} <= _named()


def test_each_make_target_that_a_skill_names_exists_in_the_makefile_part() -> None:
    held = _targets(REPO / "docs/devkit.mk")
    missing = sorted(n for n in _named() if not any(t == n or (n.endswith("-") and t.startswith(n)) for t in held))
    assert missing == []


def test_each_target_of_the_makefile_part_has_a_help_comment() -> None:
    lines = (REPO / "docs/devkit.mk").read_text(encoding="utf-8").splitlines()
    bare = [ln for ln in lines if TARGET.match(ln) and not ln.startswith(".PHONY") and "##" not in ln]
    assert bare == []


def test_the_gate_ends_with_the_summary_of_skipped_checks() -> None:
    gate = next(ln for ln in (REPO / "Makefile").read_text(encoding="utf-8").splitlines() if ln.startswith("check:"))
    assert gate.split("##")[0].split()[-1] == "check-summary"
