"""Tests for the evidence page."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from devkit_lints import evidence

pytestmark = pytest.mark.req("HR-16")

SECRET = "SECRET_TOKEN_VALUE"
IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]
TABLE = (
    "| ID | Requirement | Tests | Evals | Status |\n"
    "|---|---|---|---|---|\n"
    "| AB-M1 | text | 2 | 0 | intent not approved |\n"
    "| AB-M9 | text | 1 | 0 | traced |\n"
)
SECTIONS = [
    "Changed files",
    "Tests and requirement IDs",
    "Red then green",
    "Verify rows",
    "Reviewer verdict",
    "Slice override",
    "Work log rows",
    "Code files without a changed test",
]


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *IDENTITY, *args], check=True, capture_output=True)


def fake_trace(app: str) -> str:
    return TABLE


def write(root: Path, rel: str, text: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    run_git(tmp_path, "init", "-q", "-b", "main")
    write(tmp_path, "devkit.toml", "[slice]\nlines = 400\nids = 1\n")
    write(tmp_path, ".gitignore", "out/\n")
    write(tmp_path, "src/mod.py", f"VALUE = '{SECRET}'\n")
    write(tmp_path, "app/spec/acceptance.yaml", "requirements: []\n")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def covered(root: Path) -> None:
    write(root, "src/mod.py", f"VALUE = '{SECRET}'\nOTHER = 2\n")
    write(root, "src/test_mod.py", 'import pytest\n\n@pytest.mark.req("AB-M1")\ndef test_x() -> None: ...\n')


def page(root: Path) -> str:
    return (root / evidence.DEFAULT_PAGE).read_text()


def run(root: Path) -> int:
    return evidence.main(["--root", str(root), "--app", "app"], trace=fake_trace)


def test_page_has_each_section_and_exits_0_when_covered(repo: Path) -> None:
    covered(repo)
    write(
        repo,
        "out/red-green.jsonl",
        json.dumps(
            {"test": "t", "req": "AB-M1", "before": "failed", "before_at": "a", "after": "passed", "after_at": "b"}
        )
        + "\n",
    )
    write(repo, "docs/work-log.jsonl", '{"ref": "AB-M1", "app": "x"}\n')
    assert run(repo) == 0
    text = page(repo)
    assert all(f"## {title}" in text for title in SECTIONS)
    assert "AB-M1: red then green 1" in text
    assert "AB-M1: tests 2, intent not approved" in text
    assert "AB-M9" not in text
    assert "AB-M1: 1 rows" in text


def test_untracked_code_file_without_test_shows_and_exits_1(repo: Path) -> None:
    write(repo, "src/fresh.py", "A = 1\n")
    assert run(repo) == 1
    assert "- src/fresh.py" in page(repo).split("## Code files without a changed test")[1]


def test_test_name_that_contains_a_file_stem_does_not_cover_it(repo: Path) -> None:
    write(repo, "src/a.py", "A = 1\n")
    write(repo, "src/test_other_data.py", "def test_x() -> None: ...\n")
    assert run(repo) == 1
    assert "- src/a.py" in page(repo).split("## Code files without a changed test")[1]


def test_tracked_code_file_without_changed_test_exits_1(repo: Path) -> None:
    write(repo, "src/mod.py", "VALUE = 2\n")
    assert run(repo) == 1


def test_sections_without_source_show_a_fixed_none_line(repo: Path) -> None:
    covered(repo)
    run(repo)
    text = page(repo)
    for title in ("Reviewer verdict", "Slice override", "Work log rows", "Red then green"):
        assert text.split(f"## {title}")[1].split("##")[0].strip() == "- none"


def test_reviewer_verdict_and_override_show(repo: Path) -> None:
    covered(repo)
    write(
        repo, "out/review-verdict.json", json.dumps({"decision": "approve", "explain": ["why src/mod.py:1", "b", "c"]})
    )
    write(repo, "out/slice-plan.md", "slice-override: reason\n")
    run(repo)
    text = page(repo)
    assert "- decision: approve" in text
    assert "- questions: 3" in text
    assert "- slice-override: present" in text


def test_page_holds_no_source_text(repo: Path) -> None:
    covered(repo)
    write(repo, "src/fresh.py", f"B = '{SECRET}'\n")
    run(repo)
    assert SECRET not in page(repo)


def test_same_repo_gives_same_bytes(repo: Path) -> None:
    covered(repo)
    run(repo)
    first = (repo / evidence.DEFAULT_PAGE).read_bytes()
    run(repo)
    assert (repo / evidence.DEFAULT_PAGE).read_bytes() == first


def test_bad_base_exits_2(repo: Path) -> None:
    assert evidence.main(["--root", str(repo), "--base", "nope", "--app", "app"], trace=fake_trace) == 2


def test_verify_unavailable_when_trace_fails(repo: Path) -> None:
    covered(repo)

    def failing(app: str) -> str:
        raise evidence.TraceUnavailable("no")

    assert evidence.main(["--root", str(repo), "--app", "app"], trace=failing) == 0
    assert "- verify is not available" in page(repo)


def test_page_passes_style_lint(repo: Path) -> None:
    from devkit_lints.lint_style import check_text

    covered(repo)
    write(repo, "src/fresh.py", "A = 1\n")
    run(repo)
    assert check_text(page(repo), str(evidence.DEFAULT_PAGE)) == []


def test_skipped_folders_are_not_listed_as_uncovered(repo: Path) -> None:
    write(repo, "devkit.toml", '[slice]\nlines = 400\nids = 1\n[lints]\nskip = ["claude-evals", "fixtures"]\n')
    write(repo, "claude-evals/case/change.py", "X = 1\n")
    write(repo, "src/fixtures/sample.py", "X = 1\n")
    assert run(repo) == 0
    assert "claude-evals" not in page(repo).split("## Code files without a changed test")[1]
    assert "fixtures" not in page(repo).split("## Code files without a changed test")[1]


def test_changed_js_test_file_counts_as_a_test(repo: Path) -> None:
    write(repo, "flow/stop.js", "export const A = 1\n")
    write(repo, "flow/stop.test.js", "import { A } from './stop.js'\n")
    assert run(repo) == 0
    assert "test 1 lines new flow/stop.test.js" in page(repo)


def test_module_imported_by_a_changed_test_is_covered(repo: Path) -> None:
    write(repo, "src/helper.py", "X = 1\n")
    write(repo, "src/deep.py", "Y = 1\n")
    write(repo, "src/test_all.py", "from src import helper\n")
    write(repo, "src/helper.py", "from src import deep\nX = 1\n")
    assert run(repo) == 0
    write(repo, "src/lonely.py", "Z = 1\n")
    assert run(repo) == 1
    assert "src/lonely.py" in page(repo)


@pytest.mark.req("HR-16")
def test_page_verdict_and_record_paths_come_from_the_config(repo: Path) -> None:
    covered(repo)
    write(repo, "devkit.toml", '[evidence]\npage = "pages/e.md"\nverdict = "v/r.json"\nred_green = "rg/x.jsonl"\n')
    write(repo, "v/r.json", json.dumps({"decision": "block", "explain": []}))
    row = {"test": "t", "req": "AB-M1", "before": "failed", "before_at": "a", "after": "passed", "after_at": "b"}
    write(repo, "rg/x.jsonl", json.dumps(row) + "\n")
    assert run(repo) == 0
    text = (repo / "pages/e.md").read_text()
    assert "- decision: block" in text
    assert "AB-M1: red then green 1" in text


@pytest.mark.req("HR-16")
def test_work_log_path_comes_from_the_config(repo: Path) -> None:
    covered(repo)
    write(repo, "devkit.toml", '[worklog]\nlog = "logs/w.jsonl"\n')
    write(repo, "logs/w.jsonl", '{"ref": "AB-M1"}\n{"ref": "AB-M1"}\n')
    run(repo)
    assert "AB-M1: 2 rows" in page(repo)


@pytest.mark.req("HR-16")
def test_wrong_config_type_exits_2_and_names_the_key(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(repo, "devkit.toml", "[evidence]\npage = 3\n")
    assert run(repo) == 2
    assert "page" in capsys.readouterr().err


@pytest.mark.req("HR-17")
def test_missing_worklog_package_says_verify_is_not_available(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    covered(repo)
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
    assert evidence.main(["--root", str(repo), "--app", "app"]) == 0
    assert "- verify is not available" in page(repo)


@pytest.mark.req("HR-17")
def test_acceptance_rows_come_from_a_child_process(
    repo: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    covered(repo)
    fake = tmp_path_factory.mktemp("fake") / "devkit_worklog"
    fake.mkdir()
    (fake / "__init__.py").write_text("")
    (fake / "table.txt").write_text(TABLE)
    (fake / "acceptance.py").write_text(
        "from pathlib import Path\nprint(Path(__file__).with_name('table.txt').read_text(), end='')\n"
    )
    monkeypatch.setenv("PYTHONPATH", str(fake.parent))
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())
    assert evidence.main(["--root", str(repo), "--app", "app"]) == 0
    assert "AB-M1: tests 2, intent not approved" in page(repo)


@pytest.mark.req("HR-17")
def test_failing_child_process_says_verify_is_not_available(
    repo: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    covered(repo)
    fake = tmp_path_factory.mktemp("fake") / "devkit_worklog"
    fake.mkdir()
    (fake / "__init__.py").write_text("")
    (fake / "acceptance.py").write_text("raise SystemExit(2)\n")
    monkeypatch.setenv("PYTHONPATH", str(fake.parent))
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())
    assert evidence.main(["--root", str(repo), "--app", "app"]) == 0
    assert "- verify is not available" in page(repo)
