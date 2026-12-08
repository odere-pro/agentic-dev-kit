"""Tests for the diff budget gate and the changed-file reader."""

from __future__ import annotations

import shutil
import subprocess
from functools import cache
from pathlib import Path

import pytest

from devkit_lints import slice_check

pytestmark = pytest.mark.req("HR-15")

CONFIG = "[slice]\nlines = {lines}\nids = {ids}\n"
SECRET = "SECRET_TOKEN_VALUE"
GIT_IDENTITY = ["-c", "user.name=ci", "-c", "user.email=ci", "-c", "commit.gpgsign=false"]


_TEMPLATE_DIRS: list[str] = []


@pytest.fixture(scope="session", autouse=True)
def _template_root(tmp_path_factory: pytest.TempPathFactory) -> None:
    _TEMPLATE_DIRS.append(str(tmp_path_factory.mktemp("slice-templates")))
    base_repo.cache_clear()


def tmp_path_factory_dir() -> str:
    return _TEMPLATE_DIRS[0]


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *GIT_IDENTITY, *args], check=True, capture_output=True)


@cache
def base_repo(template_dir: str, lines: int, ids: int) -> Path:
    root = Path(template_dir) / f"base-{lines}-{ids}"
    root.mkdir(parents=True)
    run_git(root, "init", "-q", "-b", "main")
    (root / "devkit.toml").write_text(CONFIG.format(lines=lines, ids=ids))
    (root / ".gitignore").write_text("out/\n")
    (root / "keep.py").write_text("x = 1\n")
    run_git(root, "add", "-A")
    run_git(root, "commit", "-q", "-m", "base")
    return root


def make_repo(tmp_path: Path, lines: int = 300, ids: int = 1) -> Path:
    template_dir = tmp_path_factory_dir()
    shutil.copytree(base_repo(template_dir, lines, ids), tmp_path, dirs_exist_ok=True)
    return tmp_path


def write_lines(root: Path, rel: str, count: int, text: str = "value = 1") -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(text for _ in range(count)) + "\n")


def write_marked_test(root: Path, rel: str, req_id: str) -> None:
    (root / rel).write_text(f'import pytest\npytestmark = pytest.mark.req("{req_id}")\n')


def check(root: Path, *extra: str) -> int:
    return slice_check.main(["--root", str(root), "--base", "HEAD", *extra])


def test_399_production_lines_pass_and_401_fail(tmp_path: Path) -> None:
    root = make_repo(tmp_path, lines=400)
    write_lines(root, "src/mod.py", 399)
    assert check(root) == 0
    write_lines(root, "src/mod.py", 401)
    assert check(root) == 1


def test_budget_boundary_is_inclusive(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/mod.py", 300)
    assert check(root) == 0
    write_lines(root, "src/mod.py", 301)
    assert check(root) == 1


def test_two_requirement_ids_fail(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_marked_test(root, "a_test.py", "AB-M1")
    write_marked_test(root, "b_test.py", "AB-M2")
    assert check(root) == 1


def test_one_requirement_id_in_two_files_passes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_marked_test(root, "a_test.py", "AB-M1")
    write_marked_test(root, "b_test.py", "AB-M1")
    assert check(root) == 0


def test_requirement_ids_read_added_lines_of_a_tracked_test(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_marked_test(root, "a_test.py", "AB-M1")
    run_git(root, "add", "-A")
    run_git(root, "commit", "-q", "-m", "tests")
    with (root / "a_test.py").open("a") as handle:
        handle.write('\n@pytest.mark.req("AB-S1")\ndef test_x() -> None: ...\n')
    assert slice_check.build_report(root, "HEAD").ids == ["AB-S1"]
    assert check(root) == 0


def test_override_line_in_the_slice_plan_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/mod.py", 401)
    (root / "out").mkdir()
    (root / "out/slice-plan.md").write_text("# Plan\nslice-override: one generated table\n")
    assert check(root) == 0
    assert "override" in capsys.readouterr().out


def test_an_empty_override_reason_does_not_pass(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/mod.py", 401)
    (root / "out").mkdir()
    (root / "out/slice-plan.md").write_text("slice-override:   \n")
    assert check(root) == 1


def test_untracked_production_file_counts_and_fails_strict(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/new_module.py", 450)
    assert check(root) == 1


@pytest.mark.parametrize(
    ("rel", "expected"),
    [
        ("src/test_mod.py", "test"),
        ("src/mod_test.py", "test"),
        ("pkg/tests/helper.py", "test"),
        ("README.md", "doc"),
        ("docs/guide.txt", "doc"),
        ("uv.lock", "lock"),
        ("package-lock.json", "lock"),
        ("models.yaml", "data"),
        ("app/data/rows.csv", "data"),
        ("src/mod.py", "production"),
        ("Makefile", "production"),
    ],
)
def test_kind_of_each_path(rel: str, expected: str) -> None:
    assert slice_check.kind(rel) == expected


@pytest.mark.parametrize("rel", ["src/test_mod.py", "README.md", "uv.lock", "data/rows.csv"])
def test_non_production_lines_do_not_count(tmp_path: Path, rel: str) -> None:
    root = make_repo(tmp_path)
    write_lines(root, rel, 900)
    assert check(root) == 0
    assert slice_check.build_report(root, "HEAD").lines == 0


def test_tracked_change_counts_added_lines_only(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/mod.py", 200)
    run_git(root, "add", "-A")
    run_git(root, "commit", "-q", "-m", "mod")
    write_lines(root, "src/mod.py", 120, text="other = 2")
    assert slice_check.build_report(root, "HEAD").lines == 120


def test_failure_output_lists_counts_per_file_and_no_source_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/big.py", 350, text=SECRET)
    write_lines(root, "src/small.py", 60, text=SECRET)
    assert check(root) == 1
    out = capsys.readouterr().out
    assert SECRET not in out
    assert "350 src/big.py" in out and "60 src/small.py" in out
    assert "FAIL" in out and "410" in out


def test_budget_comes_from_devkit_toml(tmp_path: Path) -> None:
    root = make_repo(tmp_path, lines=50)
    write_lines(root, "src/mod.py", 60)
    assert check(root) == 1
    (root / "devkit.toml").write_text(CONFIG.format(lines=100, ids=1))
    assert check(root) == 0


def test_id_budget_comes_from_devkit_toml(tmp_path: Path) -> None:
    root = make_repo(tmp_path, ids=2)
    write_marked_test(root, "a_test.py", "AB-M1")
    write_marked_test(root, "b_test.py", "AB-M2")
    assert check(root) == 0


@pytest.mark.req("HR-14")
def test_missing_slice_table_uses_the_defaults(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "devkit.toml").write_text("[project]\n")
    run_git(root, "commit", "-q", "-am", "config")
    write_lines(root, "src/mod.py", 300)
    assert check(root) == 0
    write_lines(root, "src/mod.py", 301)
    assert check(root) == 1


@pytest.mark.req("HR-14")
def test_missing_config_file_uses_the_defaults(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "devkit.toml").unlink()
    run_git(root, "commit", "-q", "-am", "no config")
    write_lines(root, "src/mod.py", 301)
    assert check(root) == 1


@pytest.mark.req("HR-14")
@pytest.mark.parametrize("key", ["lines", "ids", "ref_pattern", "plan"])
def test_wrong_value_type_exits_2_and_names_the_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], key: str
) -> None:
    root = make_repo(tmp_path)
    wrong = {"lines": '"many"', "ids": "true", "ref_pattern": "5", "plan": "[1]"}[key]
    (root / "devkit.toml").write_text(f"[slice]\n{key} = {wrong}\n")
    assert check(root) == 2
    assert key in capsys.readouterr().err


@pytest.mark.req("HR-14")
def test_plan_path_and_ref_pattern_come_from_the_config(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "devkit.toml").write_text(
        '[slice]\nlines = 300\nids = 1\nref_pattern = "Q\\\\d+"\nplan = "notes/plan.md"\n'
    )
    write_lines(root, "src/mod.py", 400)
    (root / "notes").mkdir()
    (root / "notes/plan.md").write_text("slice-override: planned\n")
    write_marked_test(root, "a_test.py", "Q1")
    write_marked_test(root, "b_test.py", "Q2")
    report = slice_check.build_report(root, "HEAD")
    assert report.ids == ["Q1", "Q2"]
    assert report.overridden
    assert check(root) == 0


@pytest.mark.req("HR-14")
def test_malformed_config_file_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    (root / "devkit.toml").write_text("[slice\n")
    assert check(root) == 2
    assert "devkit.toml" in capsys.readouterr().err


def test_base_without_a_merge_base_exits_2_with_a_message(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    run_git(root, "checkout", "-q", "--orphan", "other")
    (root / "o.py").write_text("y = 1\n")
    run_git(root, "add", "-A")
    run_git(root, "commit", "-q", "-m", "orphan")
    code = slice_check.main(["--root", str(root), "--base", "main"])
    captured = capsys.readouterr()
    assert code == 2
    assert "no merge base between main and HEAD" in captured.err
    assert "Traceback" not in captured.err + captured.out


def test_unknown_base_exits_2_with_a_message(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    assert slice_check.main(["--root", str(root), "--base", "no-such-ref"]) == 2
    assert "no merge base" in capsys.readouterr().err


def test_option_like_base_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    assert slice_check.main(["--root", str(root), "--base=--output=x"]) == 2
    assert "is not a ref" in capsys.readouterr().err


def test_report_mode_exits_0_over_the_budget_and_prints_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_repo(tmp_path)
    write_lines(root, "src/mod.py", 500, text=SECRET)
    assert check(root, "--report") == 0
    out = capsys.readouterr().out
    assert "lines=500/300" in out and "500 src/mod.py" in out and SECRET not in out
