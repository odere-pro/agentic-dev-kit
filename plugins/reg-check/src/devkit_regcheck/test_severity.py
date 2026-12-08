"""RC-01 to RC-06: severity, WARN status, finding lines, strict mode, rules package."""

from __future__ import annotations

import pkgutil
import re
import shutil
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from devkit_regcheck import rules as rules_pkg
from devkit_regcheck.__main__ import main
from devkit_regcheck.config import Config
from devkit_regcheck.core import Check, Ctx, Finding, Rule, run_rules
from devkit_regcheck.rules import REGISTRY

FIXTURE = Path(__file__).resolve().parents[2] / "tests/fixtures/demo"
APP = "app"
OLD_IDS = {
    "gdpr": {f"GDPR-{n:02d}" for n in range(1, 11)},
    "pdl": {f"PDL-0{n}" for n in range(1, 5)},
    "mdr": {f"MDR-0{n}" for n in range(1, 6)},
    "ai-act": {f"AIA-0{n}" for n in range(1, 7)},
    "ehds": {f"EHDS-0{n}" for n in range(1, 4)},
    "nis2": {f"NIS2-0{n}" for n in range(1, 5)},
}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    root = tmp_path / "demo"
    shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.syspath_prepend(str(root))
    yield root
    for name in [m for m in sys.modules if m.startswith("demo_gate")]:
        del sys.modules[name]


def _ctx(root: Path) -> Ctx:
    return Ctx(cfg=Config.for_root(root), app=APP)


def _failing(rule_id: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        return [Finding(rule_id, "FAIL", "found it", "src/a.py:3")]

    return check


def _rule(severity: str, **extra: str) -> Rule:
    check = _failing("X-01")
    return Rule("X-01", "title", "Art 1", check, severity=severity, why="Art 1 says so", fix="do it", **extra)


@pytest.mark.req("RC-01")
def test_severity_code_rule_without_why_or_fix_raises_at_import() -> None:
    with pytest.raises(ValueError, match="X-01"):
        Rule("X-01", "title", "Art 1", _failing("X-01"), severity="high", fix="do it")
    with pytest.raises(ValueError, match="X-01"):
        Rule("X-01", "title", "Art 1", _failing("X-01"), severity="high", why="because")


@pytest.mark.req("RC-01")
def test_severity_unknown_level_raises() -> None:
    with pytest.raises(ValueError, match="severity"):
        Rule("X-01", "title", "Art 1", severity="urgent")


@pytest.mark.req("RC-01")
def test_severity_review_rule_needs_no_why_or_fix() -> None:
    assert Rule("X-02", "title", "Art 1", question="Who decides?", severity="high").check is None


@pytest.mark.req("RC-02")
@pytest.mark.parametrize("level", ["critical", "high"])
def test_severity_critical_and_high_findings_are_fail(level: str, repo: Path) -> None:
    (found,) = run_rules([_rule(level)], _ctx(repo))
    assert (found.status, found.severity, found.why, found.fix) == ("FAIL", level, "Art 1 says so", "do it")


@pytest.mark.req("RC-02")
@pytest.mark.parametrize("level", ["medium", "low"])
def test_severity_medium_and_low_findings_are_warn_with_a_human_question(level: str, repo: Path) -> None:
    (found,) = run_rules([_rule(level, human="Does QA accept this?")], _ctx(repo))
    assert (found.status, found.human) == ("WARN", "Does QA accept this?")


@pytest.mark.req("RC-02")
def test_severity_warn_exits_zero_and_fail_exits_one(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "demo_gate/client.py").write_text("X = 1\n")
    assert main(["--reg", "gdpr", "--root", str(repo)]) == 1
    capsys.readouterr()
    (repo / APP / "spec/README.md").write_text("A tool.\n")
    assert main(["--reg", "ai-act", "--root", str(repo)]) == 0
    assert "WARN 1" in capsys.readouterr().out


@pytest.mark.req("RC-03")
def test_severity_fail_line_shows_where_id_severity_why_and_fix(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / APP / "src/pkg").mkdir(parents=True, exist_ok=True)
    (repo / APP / "src/pkg/bad.py").write_text("import openai\n")
    assert main(["--reg", "gdpr", "--root", str(repo)]) == 1
    lines = capsys.readouterr().out.splitlines()
    at = next(i for i, ln in enumerate(lines) if re.match(r"^\S+: GDPR-10 (critical|high) ", ln))
    assert lines[at + 1].startswith("  why: ") and lines[at + 2].startswith("  fix: ")


@pytest.mark.req("RC-03")
def test_severity_warn_line_ends_with_a_human_line(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    readme = repo / APP / "spec/README.md"
    readme.write_text("A tool.\n")
    assert main(["--reg", "ai-act", "--root", str(repo)]) == 0
    lines = capsys.readouterr().out.splitlines()
    at = next(i for i, ln in enumerate(lines) if re.match(r"^\S+: AIA-06 (medium|low) ", ln))
    assert lines[at + 1].startswith("  why: ") and lines[at + 3].startswith("  human: ")


@pytest.mark.req("RC-04")
def test_strict_review_passes_by_default_and_fails_with_strict(repo: Path) -> None:
    assert main(["--reg", "gdpr", "--root", str(repo)]) == 0
    assert main(["--reg", "gdpr", "--root", str(repo), "--strict"]) == 1


@pytest.mark.req("RC-04")
def test_strict_answered_rules_never_fail(repo: Path) -> None:
    answers = repo / APP / "docs/reg-review.md"
    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(
        "| GDPR-08 | A person confirms each send; see app/src/send.py:12 |\n"
        "| GDPR-09 | No real data is planned; see app/spec/README.md:3 |\n"
    )
    assert main(["--reg", "gdpr", "--root", str(repo), "--strict"]) == 0


@pytest.mark.req("RC-05")
def test_severity_last_line_counts_checks_and_never_says_compliant(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--reg", "mdr", "--root", str(repo)]) == 0
    out = capsys.readouterr().out
    assert re.search(r"no violations found by these \d+ checks", out.splitlines()[-1])
    assert "compliant" not in out.lower()


@pytest.mark.req("RC-06")
def test_registry_is_a_package_with_one_module_per_document() -> None:
    names = {m.name for m in pkgutil.iter_modules(rules_pkg.__path__)}
    assert {"gdpr", "pdl", "mdr", "ai_act", "ehds", "nis2"} <= names


@pytest.mark.req("RC-06")
def test_registry_keeps_every_old_rule_id() -> None:
    assert all(OLD_IDS[reg] <= {r.id for r in REGISTRY[reg]} for reg in OLD_IDS)


@pytest.mark.req("RC-06")
def test_registry_every_code_rule_has_severity_why_and_fix() -> None:
    for rules in REGISTRY.values():
        for rule in rules:
            assert rule.severity in {"critical", "high", "medium", "low"}, rule.id
            assert rule.check is None or (rule.why and rule.fix), rule.id
