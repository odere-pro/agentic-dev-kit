from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import slice_check, slice_plan

pytestmark = pytest.mark.req("R5-S5")
ROOT = Path(__file__).resolve().parents[4]
SKILL = ROOT / "plugins/house-rules/skills/slice-plan"
HEAD = "Budget: 300 production lines and 1 requirement ID for each slice (devkit.toml [slice])."
PATTERN = r"[A-Z]+-[MS]\d+"


def section(number: int, name: str = "step", estimate: str = "80 production lines", extra: str = "") -> str:
    return (
        f"## Slice {number}: {name}\n\n- Goal: one sentence.\n- Files: app/a.py\n- First test: test_a shows it.\n"
        f"- Line estimate: {estimate}\n- Explain: why this way.{extra}\n"
    )


def plan(*sections: str, head: str = HEAD) -> str:
    return head + "\n\n" + "\n".join(sections)


def codes(text: str, lines: int = 300, ids: int = 1) -> list[str]:
    return [f.code for f in slice_plan.check_plan(text, lines, ids, PATTERN)]


def test_a_correct_plan_has_no_finding() -> None:
    assert codes(plan(section(1), section(2))) == []


def test_first_line_must_name_the_settings_source_and_the_budget() -> None:
    assert codes(plan(section(1), head="Budget: 300 lines.")) == ["PL-01"]
    assert codes(plan(section(1), head="Budget from devkit.toml [slice].")) == ["PL-02"]


def test_a_plan_without_a_slice_is_a_finding() -> None:
    assert codes(HEAD + "\n") == ["PL-03"]


def test_slices_are_numbered_from_1_in_order() -> None:
    assert codes(plan(section(1), section(3))) == ["PL-04"]
    assert codes(plan(section(2))) == ["PL-04"]


def test_a_slice_needs_a_name() -> None:
    assert codes(plan(section(1, name=""))) == ["PL-05"]


def test_a_missing_field_is_a_finding() -> None:
    text = plan(section(1).replace("- Files: app/a.py\n", ""))
    found = slice_plan.check_plan(text, 300, 1, PATTERN)
    assert [f.code for f in found] == ["PL-06"]
    assert "Files" in found[0].message


def test_fields_out_of_order_are_a_finding() -> None:
    text = plan(
        section(1).replace("- Goal: one sentence.\n- Files: app/a.py\n", "- Files: app/a.py\n- Goal: one sentence.\n")
    )
    assert codes(text) == ["PL-06"]


def test_an_empty_field_is_a_finding() -> None:
    assert codes(plan(section(1).replace("Goal: one sentence.", "Goal:"))) == ["PL-07"]


def test_a_wrapped_field_value_is_not_empty() -> None:
    text = plan(section(1).replace("- Goal: one sentence.", "- Goal:\n  one sentence."))
    assert codes(text) == []


def test_line_estimate_must_be_a_number() -> None:
    assert codes(plan(section(1, estimate="a few lines"))) == ["PL-08"]


def test_line_estimate_over_the_budget_is_a_finding_at_the_edge() -> None:
    assert codes(plan(section(1, estimate="300 production lines"))) == []
    assert codes(plan(section(1, estimate="301 production lines"))) == ["PL-09"]


def test_override_line_naming_the_slice_passes_that_slice_only() -> None:
    text = plan(
        section(1, estimate="450 lines"), section(2, estimate="450 lines"), "slice-override: slice 1 is one table\n"
    )
    found = slice_plan.check_plan(text, 300, 1, PATTERN)
    assert [(f.code, f.line > 0) for f in found] == [("PL-09", True)]
    assert "Slice 2" in found[0].message


def test_override_without_a_reason_or_slice_name_does_not_pass() -> None:
    assert codes(plan(section(1, estimate="450 lines"), "slice-override:\n")) == ["PL-09"]
    assert codes(plan(section(1, estimate="450 lines"), "slice-override: one table\n")) == ["PL-09"]


def test_more_ids_than_the_budget_is_a_finding() -> None:
    assert codes(plan(section(1, extra=" Covers AB-M1 and AB-M2."))) == ["PL-10"]
    assert codes(plan(section(1, extra=" Covers AB-M1 and AB-M1."))) == []
    assert codes(plan(section(1, extra=" Covers AB-M1 and AB-M2."), head=HEAD), ids=2) == []


def test_finding_line_points_at_the_text() -> None:
    found = slice_plan.check_plan(plan(section(1, estimate="900 lines")), 300, 1, PATTERN)
    assert found[0].line == 8
    assert found[0].render("out/p.md") == f"out/p.md:8: PL-09 {found[0].message}"


def write_root(tmp_path: Path, plan_text: str) -> Path:
    (tmp_path / "devkit.toml").write_text("[slice]\nlines = 300\nids = 1\n")
    (tmp_path / "plan.md").write_text(plan_text)
    return tmp_path


def test_cli_plan_passes_exit_0_and_prints_ok(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, plan(section(1)))
    assert slice_check.main(["--root", str(root), "--plan", "plan.md"]) == 0
    assert capsys.readouterr().out == "slice-plan: ok (1 slices)\n"


def test_cli_plan_findings_exit_1_with_file_line_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, plan(section(1, estimate="900 lines")))
    assert slice_check.main(["--root", str(root), "--plan", "plan.md"]) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("plan.md:8: PL-09 ")
    assert out[-1] == "slice-plan: 1 findings"


def test_cli_missing_plan_file_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, "")
    assert slice_check.main(["--root", str(root), "--plan", "none.md"]) == 2
    assert "none.md" in capsys.readouterr().err


def test_cli_budget_prints_values_and_source(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, "")
    assert slice_check.main(["--root", str(root), "--budget"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "lines: 300",
        "ids: 1",
        "plan: out/slice-plan.md",
        "source: devkit.toml [slice]",
    ]


def test_cli_budget_names_defaults_without_a_table(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert slice_check.main(["--root", str(tmp_path), "--budget"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "source: defaults, no [slice] table in devkit.toml"


def test_cli_bad_settings_exit_2(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[slice]\nlines = "many"\n')
    assert slice_check.main(["--root", str(tmp_path), "--budget"]) == 2


def test_example_plan_passes_the_checker(tmp_path: Path) -> None:
    root = write_root(tmp_path, "")
    assert slice_check.main(["--root", str(root), "--plan", str(SKILL / "examples/plan.md")]) == 0


def test_check_example_equals_the_command_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, "")
    code = slice_check.main(["--root", str(root), "--budget"])
    budget = capsys.readouterr().out.rstrip("\n")
    code += slice_check.main(["--root", str(root), "--plan", str(SKILL / "examples/plan.md")])
    ok = capsys.readouterr().out.rstrip("\n")
    text = (SKILL / "examples/check.md").read_text(encoding="utf-8")
    assert f"```text\n{budget}\n```" in text
    assert f"```text\n{ok}\n```" in text
    assert code == 0
