# pii-scan: synthetic
from __future__ import annotations

from pathlib import Path

import pytest

from devkit_privacy import check

pytestmark = pytest.mark.req("R5-S4")
PHONE = "070-123 " + "45 67"
REGCHECK = "regcheck: FAIL 0, PASS 7, REVIEW 2; no violations found by these 7 checks."


def fake(
    leaks: tuple[int, str] = (0, ""), hidden: str = "", reg: tuple[int, str] = (0, REGCHECK)
) -> tuple[check.Run, list[list[str]]]:
    calls: list[list[str]] = []

    def run(argv: list[str], cwd: Path) -> tuple[int, str]:
        calls.append(argv)
        if argv[0] == "gitleaks":
            return leaks
        if argv[0] == "git":
            return 0, hidden
        return reg

    return run, calls


def project(tmp_path: Path, regulations: bool = False) -> Path:
    (tmp_path / "devkit.toml").write_text('[project]\napps = ["app"]\n')
    if regulations:
        (tmp_path / "app/spec").mkdir(parents=True)
        (tmp_path / "app/spec/regulations.yaml").write_text("regulations: []\n")
    return tmp_path


def run_main(root: Path, run: check.Run, tools: bool = True, reg: bool = True) -> int:
    return check.main(
        ["--root", str(root)], run=run, has_tool=lambda _n: tools, has_module=lambda _n: reg, find_regcheck=lambda: None
    )


def test_clean_repo_prints_the_sample_shape_and_exits_0(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = project(tmp_path, regulations=True)
    run, calls = fake()
    assert run_main(root, run) == 0
    assert capsys.readouterr().out.splitlines() == [
        "check-privacy",
        "1 pii-scan   0",
        "2 secrets    0 leaks",
        "3 hidden     0",
        "4 gdpr       PASS 7, REVIEW 2, FAIL 0",
        "Result: no personal data found by these checks. This is not a compliance statement.",
    ]
    assert ["gitleaks", "dir", ".", "--no-banner", "--redact"] in calls
    assert ["git", "ls-files", "-ci", "--exclude-standard"] in calls
    assert any(c[1:] == ["-m", "devkit_regcheck", "--reg", "gdpr", "--app", "all"] for c in calls)


def test_missing_tools_are_skipped_with_the_reason(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, calls = fake()
    assert run_main(project(tmp_path), run, tools=False, reg=False) == 0
    out = capsys.readouterr().out
    assert "2 secrets    skipped: gitleaks not installed" in out
    assert "4 gdpr       skipped: reg-check not installed" in out
    assert not [c for c in calls if c[0] == "gitleaks"]


def test_no_regulations_file_skips_step_4(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake()
    assert run_main(project(tmp_path), run) == 0
    assert "4 gdpr       skipped: no regulations file" in capsys.readouterr().out


def test_findings_exit_1_and_name_places_not_values(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = project(tmp_path)
    (root / "doc.md").write_text(f"call {PHONE}\n")
    run, _ = fake(leaks=(1, "leaks found: 3 secret-value"), hidden=".env.local\nkeep/.gitkeep\n")
    assert run_main(root, run) == 1
    out = capsys.readouterr().out
    assert "1 pii-scan   1" in out and "2 secrets    3 leaks" in out and "3 hidden     1" in out
    assert "doc.md:1: phone" in out and ".env.local" in out
    assert "Result: 5 findings." in out
    assert "070" not in out and "secret-value" not in out


def test_gitleaks_failure_without_a_count_counts_one_leak(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake(leaks=(1, "boom"))
    assert run_main(project(tmp_path), run) == 1
    assert "2 secrets    1 leaks" in capsys.readouterr().out


def test_a_gdpr_fail_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake(reg=(1, "regcheck: FAIL 2, PASS 5; 2 violations found."))
    assert run_main(project(tmp_path, regulations=True), run) == 1
    out = capsys.readouterr().out
    assert "4 gdpr       PASS 5, REVIEW 0, FAIL 2" in out and "Result: 2 findings." in out


def test_an_unreadable_regcheck_summary_is_a_bad_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake(reg=(2, "regcheck: unknown app"))
    assert run_main(project(tmp_path, regulations=True), run) == 2
    assert "regcheck" in capsys.readouterr().out


def test_a_bad_root_exits_2_and_names_it(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake()
    assert run_main(tmp_path / "missing", run) == 2
    assert "missing" in capsys.readouterr().out


def test_run_command_reports_exit_and_output_and_a_missing_program(tmp_path: Path) -> None:
    code, text = check.run_command(["git", "--version"], tmp_path)
    assert code == 0 and "git" in text
    assert check.run_command(["no-such-program-xyz"], tmp_path)[0] == 127


def one_source(tmp_path: Path, source: str) -> tuple[Path, check.Run]:
    root = project(tmp_path, regulations=source == "gdpr")
    if source == "pii":
        (root / "doc.md").write_text(f"call {PHONE}\n")
        return root, fake()[0]
    if source == "leaks":
        return root, fake(leaks=(1, "leaks found: 2"))[0]
    if source == "hidden":
        return root, fake(hidden="a.txt\nb.txt\nkeep/.gitkeep\n")[0]
    return root, fake(reg=(1, "regcheck: FAIL 4, PASS 1; 4 violations found."))[0]


@pytest.mark.parametrize(
    ("source", "count", "line"),
    [
        ("pii", 1, "1 pii-scan   1"),
        ("leaks", 2, "2 secrets    2 leaks"),
        ("hidden", 2, "3 hidden     2"),
        ("gdpr", 4, "4 gdpr       PASS 1, REVIEW 0, FAIL 4"),
    ],
)
def test_each_finding_source_alone_exits_1_with_its_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str, count: int, line: str
) -> None:
    root, run = one_source(tmp_path, source)
    assert run_main(root, run) == 1
    out = capsys.readouterr().out.splitlines()
    word = "finding" if count == 1 else "findings"
    assert line in out
    assert f"Result: {count} {word}. This is not a compliance statement." in out


def test_a_clean_run_exits_0_with_zero_counts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run, _ = fake(hidden="keep/.gitkeep\n")
    assert run_main(project(tmp_path, regulations=True), run) == 0
    out = capsys.readouterr().out
    assert "1 pii-scan   0" in out and "3 hidden     0" in out and "Result: no personal data" in out


def test_skipped_steps_alone_exit_0_even_when_the_tools_would_fail(tmp_path: Path) -> None:
    run, calls = fake(leaks=(1, "leaks found: 9"), reg=(1, "regcheck: FAIL 9"))
    assert run_main(project(tmp_path), run, tools=False, reg=False) == 0
    assert [c for c in calls if c[0] != "git"] == []


def test_a_bad_root_exit_code_is_2_and_runs_nothing(tmp_path: Path) -> None:
    run, calls = fake()
    assert run_main(tmp_path / "nope", run) == 2
    assert calls == []


def custom_regulations(tmp_path: Path, setting: str, file: str) -> Path:
    (tmp_path / "devkit.toml").write_text(f'[project]\napps = ["app"]\n\n[regcheck]\nregulations = "{setting}"\n')
    (tmp_path / file).parent.mkdir(parents=True)
    (tmp_path / file).write_text("regulations: []\n")
    return tmp_path


def test_a_gdpr_fail_with_a_custom_regulations_path_counts_as_a_finding(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = custom_regulations(tmp_path, "{app}/compliance/regs.yaml", "app/compliance/regs.yaml")
    run, _ = fake(reg=(1, "regcheck: FAIL 2, PASS 5; 2 violations found."))
    assert run_main(root, run) == 1
    out = capsys.readouterr().out
    assert "4 gdpr       PASS 5, REVIEW 0, FAIL 2" in out and "Result: 2 findings." in out


def test_a_custom_regulations_path_ignores_the_default_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = custom_regulations(tmp_path, "{app}/compliance/regs.yaml", "app/spec/regulations.yaml")
    run, _ = fake()
    assert run_main(root, run) == 0
    assert "4 gdpr       skipped: no regulations file" in capsys.readouterr().out


def test_an_empty_regulations_setting_skips_step_4(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = custom_regulations(tmp_path, "", "app/spec/regulations.yaml")
    run, _ = fake()
    assert run_main(root, run) == 0
    assert "4 gdpr       skipped: no regulations file" in capsys.readouterr().out
