"""Tests for the test intent report."""

from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import intent

pytestmark = pytest.mark.req("HR-19")

MUST_COUNT = 3
SECRET = "PLANTED_LITERAL_VALUE"

CORE = "def run(x):\n    return x\n\n\ndef _hidden(x):\n    return x\n"
TESTS = f'''
import pytest
from pkg.core import _hidden, run
from pkg.testkit import fake

pytestmark = pytest.mark.req("AB-M1")


def test_clean():
    assert run(1) == 1


def test_masks_strings():
    assert run("{SECRET}") == "{SECRET}"


def test_count(fake_model):
    run(2)
    assert fake_model.call_count == 1


def test_private():
    assert _hidden(3) == 3


@pytest.mark.req("AB-M2")
def test_second():
    with pytest.raises(ValueError):
        run(4)


class TestGroup:
    @pytest.mark.req("AB-M2")
    def test_method(self):
        assert run(5) == 5
'''


def build_app(root: Path, musts: int = 3) -> None:
    (root / "app" / "spec").mkdir(parents=True)
    ids = [f"AB-M{n}" for n in range(1, musts + 1)] + ["AB-S1"]
    entries = "".join(f"  - id: {i}\n    given: g\n    when: w\n    then: t\n" for i in ids)
    (root / "app" / "spec" / "acceptance.yaml").write_text("requirements:\n" + entries)
    pkg = root / "app" / "src" / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "core.py").write_text(CORE)
    (pkg / "testkit.py").write_text("fake = 1\n")
    (pkg / "test_core.py").write_text(TESTS)


def report(root: Path, tmp_path: Path) -> str:
    out = tmp_path / "report.md"
    assert intent.main(["--app", "app", "--out", str(out), "--root", str(root)]) == intent.EXIT_OK
    return out.read_text(encoding="utf-8")


def row_of(text: str, name: str) -> str:
    (line,) = [ln for ln in text.splitlines() if f"::{name}`" in ln]
    return line


def test_report_has_one_section_per_must(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)
    assert report(root, tmp_path).count("\n## AB-M") == MUST_COUNT


def test_should_requirement_gets_no_section(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    assert "## AB-S1" not in report(root, tmp_path)


def test_criterion_without_test_shows_no_test(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    text = report(root, tmp_path)

    assert text.split("## AB-M3")[1].count("Tests: no test") == 1
    assert "Tests: no test" not in text.split("## AB-M3")[0]


def test_call_count_assert_is_flagged(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    text = report(root, tmp_path)

    assert row_of(text, "test_count").rstrip().endswith("| call count |")
    assert "private helper" not in row_of(text, "test_count")


def test_private_helper_is_flagged(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    assert row_of(report(root, tmp_path), "test_private").rstrip().endswith("| private helper |")


def test_clean_test_has_no_flag_and_names_its_entry_point(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    row = row_of(report(root, tmp_path), "test_clean")

    assert "| `run` |" in row
    assert row.rstrip().endswith("| - |")


def test_every_row_names_an_entry_point(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    rows = [ln for ln in report(root, tmp_path).splitlines() if ln.startswith("| `app/")]

    assert len(rows) == 8
    assert all("none found" not in ln for ln in rows if "test_count" not in ln)


def test_string_values_never_reach_the_report(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    assert SECRET not in report(root, tmp_path)


def test_marks_from_function_class_method_and_module_are_read(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)

    section = report(root, tmp_path).split("## AB-M2")[1].split("## AB-M3")[0]

    assert "test_second" in section
    assert "TestGroup.test_method" in section
    assert "test_clean" not in section


def test_missing_acceptance_file_exits_with_error(tmp_path: Path) -> None:
    assert intent.main(["--app", "app", "--root", str(tmp_path)]) == intent.EXIT_ERROR


def test_paths_come_from_devkit_toml(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)
    (root / "app" / "spec" / "acceptance.yaml").rename(root / "accept.yaml")
    (root / "devkit.toml").write_text(
        '[worklog]\nacceptance = "accept.yaml"\n[evidence]\nintent = "pages/{app}-intent.md"\n'
    )
    assert intent.main(["--app", "app", "--root", str(root)]) == intent.EXIT_OK
    assert (root / "pages" / "app-intent.md").read_text(encoding="utf-8").count("\n## AB-M") == MUST_COUNT


def test_default_output_is_the_docs_page_of_the_app(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    build_app(root)
    assert intent.main(["--app", "app", "--root", str(root)]) == intent.EXIT_OK
    assert (root / "app" / "docs" / "test-intent.md").is_file()


def test_wrong_config_type_exits_2_and_names_the_key(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "devkit.toml").write_text("[worklog]\nacceptance = 1\n")
    assert intent.main(["--app", "app", "--root", str(tmp_path)]) == intent.EXIT_ERROR
    assert "acceptance" in capsys.readouterr().err
