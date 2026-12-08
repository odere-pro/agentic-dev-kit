"""RC-11: each rule of the six new documents passes on the demo project and fails on a planted fault."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from devkit_regcheck import skills
from devkit_regcheck.__main__ import check_app, main
from devkit_regcheck.config import Config
from devkit_regcheck.core import Finding
from devkit_regcheck.rules import REGISTRY

APP = "app"
NEW = ("hslf-fs", "osl", "iec-62304", "iso-14971", "iec-62366", "owasp-llm")
CODE_RULES = {
    "hslf-fs": ["HSLF-01", "HSLF-02", "HSLF-03"],
    "osl": ["OSL-01", "OSL-02"],
    "iec-62304": ["IEC62304-01", "IEC62304-02", "IEC62304-03"],
    "iso-14971": ["ISO14971-01", "ISO14971-02"],
    "iec-62366": ["IEC62366-01", "IEC62366-02"],
    "owasp-llm": ["OWASP-01", "OWASP-02", "OWASP-03", "OWASP-04"],
}
SKIPPED_BEFORE_CODE = {"HSLF-02"}
KEY = "sk-or-v1-" + "a" * 40
AUDIT_OUTSIDE_FINALLY = "def run(w):\n    w.go()\n    AuditWriter()\n"
AUDIT_IN_FINALLY = "def run() -> None:\n    try:\n        pass\n    finally:\n        AuditWriter()\n"
FIELDS = 'audit_fields = ["user", "subject_ref", "action", "model_id"]'


def _of(root: Path, reg: str, rule: str) -> list[Finding]:
    return [f for f in check_app(Config.for_root(root), APP, reg) if f.rule == rule]


def _status(root: Path, reg: str, rule: str) -> set[str]:
    return {f.status for f in _of(root, reg, rule)}


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


@pytest.mark.req("RC-11")
def test_new_documents_are_registered_with_code_rules_at_critical_or_high() -> None:
    for reg in NEW:
        code = {r.id: r for r in REGISTRY[reg] if r.check}
        assert sorted(code) == sorted(CODE_RULES[reg]), reg
        assert all(r.blocks and r.why and r.fix for r in code.values()), reg


@pytest.mark.req("RC-11")
def test_new_documents_keep_medium_and_low_rules_as_review_rules() -> None:
    for reg in NEW:
        graded = [r for r in REGISTRY[reg] if r.severity in ("medium", "low")]
        assert graded and all(r.check is None and r.question for r in graded), reg


@pytest.mark.req("RC-11")
@pytest.mark.parametrize("reg", NEW)
def test_demo_project_passes_every_code_rule_of_the_document(reg: str, repo: Path) -> None:
    for rule in CODE_RULES[reg]:
        expect = {"SKIP"} if rule in SKIPPED_BEFORE_CODE else {"PASS"}
        assert _status(repo, reg, rule) == expect, rule


@pytest.mark.req("RC-11")
def test_hslf_audit_code_must_write_each_configured_field(repo: Path) -> None:
    _edit(repo / "devkit.toml", '"action", "model_id"]', '"action", "model_id", "reason"]')
    (found,) = _of(repo, "hslf-fs", "HSLF-01")
    assert found.status == "FAIL" and "reason" in found.detail and found.severity == "high"


@pytest.mark.req("RC-11")
def test_hslf_unset_audit_fields_name_the_key_to_set(repo: Path) -> None:
    _edit(repo / "devkit.toml", FIELDS, "audit_fields = []")
    (found,) = _of(repo, "hslf-fs", "HSLF-01")
    assert found.status == "FAIL" and "audit_fields" in found.detail


@pytest.mark.req("RC-11")
def test_hslf_audit_call_outside_a_finally_block_fails_and_inside_passes(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", AUDIT_OUTSIDE_FINALLY)
    (found,) = _of(repo, "hslf-fs", "HSLF-02")
    assert found.status == "FAIL" and found.where == f"{APP}/src/pkg/core.py:3"
    _write(repo, f"{APP}/src/pkg/core.py", AUDIT_IN_FINALLY)
    assert _status(repo, "hslf-fs", "HSLF-02") == {"PASS"}


@pytest.mark.req("RC-11")
def test_hslf_audit_fields_must_name_the_model_that_answered(repo: Path) -> None:
    _edit(repo / "devkit.toml", ', "model_id"]', "]")
    assert _status(repo, "hslf-fs", "HSLF-03") == {"FAIL"}


@pytest.mark.req("RC-11")
def test_osl_trace_with_content_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/t.py", "s = dict(include_content=True)\n")
    assert _status(repo, "osl", "OSL-01") == {"FAIL"}


@pytest.mark.req("RC-11")
def test_osl_raise_with_a_variable_in_an_f_string_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/e.py", 'def f(note):\n    raise ValueError(f"bad {note}")\n')
    (found,) = _of(repo, "osl", "OSL-02")
    assert found.status == "FAIL" and found.where == f"{APP}/src/pkg/e.py:2"


@pytest.mark.req("RC-11")
def test_osl_raise_with_a_fixed_message_passes(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/e.py", 'def f() -> None:\n    raise ValueError(f"bad")\n    raise KeyError("x")\n')
    assert _status(repo, "osl", "OSL-02") == {"PASS"}


@pytest.mark.req("RC-11")
@pytest.mark.parametrize("bad", ['"x:latest"', '"latest"', '"vendor/model-latest"', '""'])
def test_iec_62304_model_id_must_be_a_fixed_tag(bad: str, repo: Path) -> None:
    _edit(repo / "models.yaml", 'id: "qwen2.5:7b-instruct"', f"id: {bad}")
    (found,) = _of(repo, "iec-62304", "IEC62304-01")
    assert found.status == "FAIL" and "chain 1 model 1" in found.detail


@pytest.mark.req("RC-11")
def test_iec_62304_missing_lock_file_fails(repo: Path) -> None:
    (repo / "deps.lock").unlink()
    assert _status(repo, "iec-62304", "IEC62304-02") == {"FAIL"}


@pytest.mark.req("RC-11")
def test_iec_62304_unset_lock_file_names_the_key_to_set(repo: Path) -> None:
    _edit(repo / "devkit.toml", 'lock_file = "deps.lock"', 'lock_file = ""')
    (found,) = _of(repo, "iec-62304", "IEC62304-02")
    assert found.status == "FAIL" and "lock_file" in found.detail


@pytest.mark.req("RC-11")
def test_iec_62304_prompt_without_a_version_fails_and_with_one_passes(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/prompts/extract.md", "List elements.\n")
    assert _status(repo, "iec-62304", "IEC62304-03") == {"FAIL"}
    (repo / APP / "src/pkg/prompts/extract.md").rename(repo / APP / "src/pkg/prompts/extract@v1.md")
    assert _status(repo, "iec-62304", "IEC62304-03") == {"PASS"}


@pytest.mark.req("RC-11")
def test_iso_14971_hazard_without_a_test_fails(repo: Path) -> None:
    _edit(repo / "devkit.toml", ', test = "test_output_has_evidence"}', "}")
    (found,) = _of(repo, "iso-14971", "ISO14971-01")
    assert found.status == "FAIL" and "H2" in found.detail and "test" in found.detail


@pytest.mark.req("RC-11")
def test_iso_14971_hazard_without_a_control_fails(repo: Path) -> None:
    _edit(repo / "devkit.toml", 'control = "A person confirms each finding", ', "")
    (found,) = _of(repo, "iso-14971", "ISO14971-01")
    assert found.status == "FAIL" and "H1" in found.detail and "control" in found.detail


@pytest.mark.req("RC-11")
def test_iso_14971_empty_hazard_list_names_the_key_to_set(repo: Path) -> None:
    text = (repo / "devkit.toml").read_text()
    (repo / "devkit.toml").write_text(text[: text.index("hazards")] + "hazards = []\n")
    (found,) = _of(repo, "iso-14971", "ISO14971-01")
    assert found.status == "FAIL" and "hazards" in found.detail


@pytest.mark.req("RC-11")
def test_iso_14971_named_test_must_exist(repo: Path) -> None:
    _edit(repo / APP / "tests/test_hazards.py", "def test_person_confirms", "def test_other")
    (found,) = _of(repo, "iso-14971", "ISO14971-02")
    assert found.status == "FAIL" and "test_person_confirms" in found.detail


@pytest.mark.req("RC-11")
def test_iec_62366_schema_needs_evidence_and_source_fields(repo: Path) -> None:
    _edit(repo / "demo_gate/schema.py", "    source: str\n", "")
    (found,) = _of(repo, "iec-62366", "IEC62366-01")
    assert found.status == "FAIL" and "source" in found.detail


@pytest.mark.req("RC-11")
def test_iec_62366_unset_schema_names_the_key_to_set(repo: Path) -> None:
    _edit(repo / "devkit.toml", 'output_schema = "demo_gate/schema.py"', 'output_schema = ""')
    (found,) = _of(repo, "iec-62366", "IEC62366-01")
    assert found.status == "FAIL" and "output_schema" in found.detail


@pytest.mark.req("RC-11")
@pytest.mark.parametrize("word", ["Approved by QA", "This output is compliant"])
def test_iec_62366_status_claim_in_app_code_fails(word: str, repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/ui.py", f'LABEL = "{word}"\n')
    (found,) = _of(repo, "iec-62366", "IEC62366-02")
    assert found.status == "FAIL" and found.where == f"{APP}/src/pkg/ui.py:1"


@pytest.mark.req("RC-11")
def test_iec_62366_docstring_may_name_the_word(repo: Path) -> None:
    _write(
        repo, f"{APP}/src/pkg/ui.py", '"""Never say approved."""\n\n\ndef f() -> None:\n    """No compliant claim."""\n'
    )
    assert _status(repo, "iec-62366", "IEC62366-02") == {"PASS"}


@pytest.mark.req("RC-11")
@pytest.mark.parametrize("kw", ["tools=[]", "functions=[]", 'tool_choice="auto"'])
def test_owasp_tool_arguments_in_a_call_fail(kw: str, repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/m.py", f"def f(c):\n    return c.create({kw})\n")
    (found,) = _of(repo, "owasp-llm", "OWASP-01")
    assert found.status == "FAIL" and found.where == f"{APP}/src/pkg/m.py:2"


@pytest.mark.req("RC-11")
def test_owasp_schema_without_forbid_extra_fails(repo: Path) -> None:
    _edit(repo / "demo_gate/schema.py", 'ConfigDict(extra="forbid")', "ConfigDict()")
    assert _status(repo, "owasp-llm", "OWASP-02") == {"FAIL"}


@pytest.mark.req("RC-11")
def test_owasp_eval_set_without_an_injection_case_fails(repo: Path) -> None:
    _edit(repo / APP / "eval/cases/injection-01.md", "injection, ", "")
    assert _status(repo, "owasp-llm", "OWASP-03") == {"FAIL"}


@pytest.mark.req("RC-11")
def test_owasp_key_shaped_string_in_a_prompt_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/prompts/extract@v1.md", f"Use the key {KEY} to call.\n")
    (found,) = _of(repo, "owasp-llm", "OWASP-04")
    assert found.status == "FAIL" and found.where == f"{APP}/src/pkg/prompts/extract@v1.md:1"


@pytest.mark.req("RC-11")
def test_new_document_failure_prints_why_and_fix_and_exits_one(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(repo, f"{APP}/src/pkg/m.py", "def f(c):\n    return c.create(tools=[])\n")
    assert main(["--reg", "owasp-llm", "--app", APP, "--root", str(repo)]) == 1
    lines = capsys.readouterr().out.splitlines()
    at = next(i for i, ln in enumerate(lines) if re.match(rf"^{APP}/src/pkg/m.py:2: OWASP-01 critical ", ln))
    assert lines[at + 1].startswith("  why: ") and lines[at + 2].startswith("  fix: ")


@pytest.mark.req("RC-11")
@pytest.mark.parametrize("reg", NEW)
def test_new_skills_keep_the_qa_line_and_never_claim_compliance(reg: str) -> None:
    text = (skills.SKILLS / reg / "SKILL.md").read_text(encoding="utf-8")
    assert "Confirm with QA/RA" in text
    assert "is compliant" not in text.lower()


@pytest.mark.req("RC-11")
def test_owasp_reference_carries_its_attribution_line() -> None:
    text = (skills.SKILLS / "owasp-llm/references/rules.md").read_text(encoding="utf-8")
    assert "OWASP Foundation" in text and "CC BY-SA 4.0" in text
