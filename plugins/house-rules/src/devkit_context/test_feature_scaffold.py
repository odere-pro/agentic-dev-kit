from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from devkit_context import scaffold
from devkit_context.__main__ import main
from devkit_lints import lint_frontmatter, lint_structure
from devkit_lints.structure_tables import feature_map

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "structure" / "good"
CLOCK = datetime(2026, 12, 14, 9, 30, 0, tzinfo=UTC)
DESCRIPTION = "Sends the daily report."
NEW = [
    "src/AGENTS.md",
    "src/gamma/AGENTS.md",
    "src/gamma/TODO.md",
    "src/gamma/__init__.py",
    "src/gamma/tests/test_gamma.py",
]


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    root = Path(shutil.copytree(GOOD, tmp_path / "good"))
    (root / "devkit.toml").write_text(
        (root / "devkit.toml").read_text() + '\n[frontmatter]\nscopes = ["src"]\nexempt = ["docs/*", "src/notes/*"]\n'
    )
    return root


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def make(root: Path, *argv: str) -> int:
    return main(["--root", str(root), "new-feature", *argv], clock=lambda: CLOCK)


@pytest.mark.req("FF-09")
def test_a_new_feature_passes_each_folder_check(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert make(tree, "src/gamma", "--description", DESCRIPTION) == 0
    assert capsys.readouterr().out.splitlines() == NEW
    assert lint_structure.lint(tree, lint_structure.load(tree)) == []
    scope = lint_frontmatter.load_scope(tree)
    assert scope is not None
    assert [f for f in lint_frontmatter.lint(scope) if f.path.startswith("src/")] == []


@pytest.mark.req("FF-09")
def test_a_new_feature_has_its_row_its_block_and_an_empty_todo(tree: Path) -> None:
    make(tree, "src/gamma", "--description", DESCRIPTION)
    assert feature_map((tree / "src" / "AGENTS.md").read_text()) == {"alpha": set(), "beta": {"alpha"}, "gamma": set()}
    agents = (tree / "src" / "gamma" / "AGENTS.md").read_text()
    assert agents.startswith(
        f'---\ndescription: "{DESCRIPTION}"\ntags: [agents, gamma]\ntimestamp: 2026-12-14T09:30:00Z\n'
    )
    assert "| `__init__.py` | The public names of the feature |" in agents
    assert "**Bottom line:** 0 open items." in (tree / "src" / "gamma" / "TODO.md").read_text()


@pytest.mark.req("FF-09")
def test_the_first_test_has_a_requirement_mark_and_fails(tree: Path) -> None:
    make(tree, "src/gamma", "--description", DESCRIPTION, "--req", "GM-01")
    text = (tree / "src" / "gamma" / "tests" / "test_gamma.py").read_text()
    assert '@pytest.mark.req("GM-01")' in text
    space: dict[str, object] = {}
    exec(compile(text, "test_gamma.py", "exec"), space)  # noqa: S102
    with pytest.raises(pytest.fail.Exception):
        space["test_gamma_has_its_first_behaviour"]()  # type: ignore[operator]


@pytest.mark.req("FF-09")
def test_tests_beside_puts_the_test_in_the_folder_and_a_root_without_a_map_gets_one(tree: Path) -> None:
    config = tree / "devkit.toml"
    config.write_text(config.read_text().replace('tests = "folder"', 'tests = "beside"'))
    doc = tree / "src" / "AGENTS.md"
    doc.write_text(doc.read_text().split("| Feature |")[0])
    paths = scaffold.new_feature(tree, "src/gamma", DESCRIPTION, lambda: CLOCK)
    assert tree / "src" / "gamma" / "test_gamma.py" in paths
    assert "\n## Feature map\n" in doc.read_text()
    assert feature_map(doc.read_text()) == {"gamma": set()}


@pytest.mark.req("FF-09")
def test_json_gives_the_paths_with_a_schema(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(tree), "--json", "new-feature", "src/gamma", "--description", DESCRIPTION]) == 0
    assert json.loads(capsys.readouterr().out) == {"schema": 1, "command": "new-feature", "paths": NEW, "written": True}


@pytest.mark.req("FF-10")
@pytest.mark.parametrize(
    ("folder", "description", "message"),
    [
        ("src/alpha", DESCRIPTION, "src/alpha exists"),
        ("src/Gamma", DESCRIPTION, "Gamma is not a lower-case snake case name"),
        ("src/gamma-two", DESCRIPTION, "gamma-two is not a lower-case snake case name"),
        ("docs/gamma", DESCRIPTION, "docs is not in [structure] roots: src"),
        ("../gamma", DESCRIPTION, "must be a path in the repo"),
        ("/src/gamma", DESCRIPTION, "must be a path in the repo"),
        ("src/gamma", "No period", "ends with a period"),
        ("src/gamma", 'Says "hi".', "ends with a period"),
        ("src/gamma", "One | two.", "ends with a period"),
        (
            "src/gamma",
            "The daily report that is sent to each customer of the shop by the tool at the end of each day of the week "
            "is made from the orders of that day and from the old orders of the month.",
            "FB-03",
        ),
    ],
)
def test_a_refused_folder_changes_no_file(
    tree: Path, folder: str, description: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    before = snapshot(tree)
    assert make(tree, folder, "--description", description) == 2
    assert message in capsys.readouterr().err
    assert snapshot(tree) == before


@pytest.mark.req("FF-10")
def test_a_root_without_its_agents_file_is_refused(tree: Path) -> None:
    (tree / "src" / "AGENTS.md").unlink()
    before = snapshot(tree)
    with pytest.raises(scaffold.ScaffoldError, match=r"AGENTS\.md is missing"):
        scaffold.new_feature(tree, "src/gamma", DESCRIPTION, lambda: CLOCK)
    assert snapshot(tree) == before


@pytest.mark.req("FF-10")
def test_a_root_glob_of_the_settings_is_accepted(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[structure]\nroots = ["plugins/*/src"]\n')
    (tmp_path / "plugins" / "one" / "src").mkdir(parents=True)
    (tmp_path / "plugins" / "one" / "src" / "AGENTS.md").write_text("# src\n")
    paths = scaffold.new_feature(tmp_path, "plugins/one/src/gamma", DESCRIPTION, lambda: CLOCK)
    assert tmp_path / "plugins" / "one" / "src" / "gamma" / "AGENTS.md" in paths


@pytest.mark.req("FF-09")
def test_a_dry_run_prints_the_paths_and_writes_no_file(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = snapshot(tree)
    assert make(tree, "src/gamma", "--description", DESCRIPTION, "--dry-run") == 0
    assert capsys.readouterr().out.splitlines() == NEW
    assert snapshot(tree) == before
