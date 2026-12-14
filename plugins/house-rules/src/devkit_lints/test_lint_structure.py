from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_structure

pytestmark = pytest.mark.req("HR-27")
ROOT = Path(__file__).resolve().parents[4]
FRONT = '---\ndescription: "Text."\ntags: [agents, {name}]\ntimestamp: 2026-12-12T10:00:00Z\n---\n\n'
TABLE = "| Item | Why it is open | Who decides |\n|---|---|---|\n"


def agents_md(name: str) -> str:
    return (
        FRONT.format(name=name) + f"# {name}\n\n**Bottom line:** one line.\n\n## Why\n\nA reason.\n\n## How\n\nSteps.\n"
    )


def todo_md(name: str, rows: int, count: int | None = None) -> str:
    n = rows if count is None else count
    body = "".join(f"| Item {i} | A reason | owner |\n" for i in range(rows))
    noun = "item" if n == 1 else "items"
    return (
        FRONT.format(name=name)
        + f"# TODO: {name}\n\n**Bottom line:** {n} open {noun}. Remove an item when it is done.\n\n"
        + TABLE
        + body
    )


def feature(root: Path, name: str, rows: int = 1, tests: str = "tests") -> Path:
    folder = root / "src" / name
    (folder / "tests").mkdir(parents=True)
    (folder / "__init__.py").write_text("")
    (folder / "AGENTS.md").write_text(agents_md(name))
    (folder / "TODO.md").write_text(todo_md(name, rows))
    target = folder / "tests" / "test_a.py" if tests == "tests" else folder / "test_a.py"
    target.write_text("")
    return folder


def repo(tmp_path: Path, config: str = "") -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "devkit.toml").write_text(config)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "AGENTS.md").write_text(agents_md("src"))
    return tmp_path


def run(root: Path) -> list[str]:
    return [str(p) for p in lint_structure.lint(root, lint_structure.load(root))]


def test_real_repo_passes() -> None:
    assert lint_structure.main(["--root", str(ROOT)]) == 0


def test_a_good_feature_passes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    feature(repo(tmp_path), "merge")
    assert lint_structure.main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "lint-structure: 0 problems in 1 feature folders"


def test_a_feature_without_its_docs_and_tests_gives_three_problems(tmp_path: Path) -> None:
    root = repo(tmp_path)
    (root / "src" / "merge").mkdir()
    (root / "src" / "merge" / "__init__.py").write_text("")
    assert run(root) == [
        "src/merge/AGENTS.md: FS-01 missing",
        "src/merge/TODO.md: FS-03 missing",
        "src/merge: FS-07 no test_*.py file in src/merge/tests",
    ]


def test_hidden_and_cache_folders_are_not_features(tmp_path: Path) -> None:
    root = repo(tmp_path)
    for name in (".hidden", "__pycache__", "pkg.egg-info"):
        (root / "src" / name).mkdir()
    assert run(root) == []


def test_the_root_map_needs_an_agents_file(tmp_path: Path) -> None:
    root = repo(tmp_path)
    (root / "src" / "AGENTS.md").unlink()
    assert run(root) == ["src/AGENTS.md: FS-01 missing"]


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ('description: "Text."\n', "", "FS-02 front matter has no description"),
        ("---\ndescription", "description", "FS-02 no front matter"),
        ("# merge\n", "# other\n", "FS-02 the first heading is not '# merge'"),
        ("**Bottom line:** one line.\n", "", "FS-02 no line that starts with **Bottom line:**"),
        ("## Why\n", "## Reason\n", "FS-02 no heading ## Why"),
        ("## How\n", "## Steps\n", "FS-02 no heading ## How"),
    ],
)
def test_each_part_of_the_agents_shape_is_checked(tmp_path: Path, old: str, new: str, problem: str) -> None:
    folder = feature(repo(tmp_path), "merge")
    path = folder / "AGENTS.md"
    path.write_text(path.read_text().replace(old, new, 1))
    assert run(tmp_path) == [f"src/merge/AGENTS.md: {problem}"]


def test_the_todo_count_must_match_the_table(tmp_path: Path) -> None:
    folder = feature(repo(tmp_path), "merge")
    (folder / "TODO.md").write_text(todo_md("merge", rows=2, count=3))
    assert run(tmp_path) == ["src/merge/TODO.md: FS-05 the bottom line says 3 open items, the table has 2"]


def test_an_empty_todo_needs_no_rows(tmp_path: Path) -> None:
    folder = feature(repo(tmp_path), "merge")
    (folder / "TODO.md").write_text(todo_md("merge", rows=0))
    assert run(tmp_path) == []


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("# TODO: merge\n", "# merge\n", "FS-04 the first heading is not '# TODO: merge'"),
        (
            "Remove an item when it is done.",
            "Done.",
            "FS-04 no line '**Bottom line:** N open items. Remove an item when it is done.'",
        ),
        (
            "| Item | Why it is open | Who decides |",
            "| Item | Why |",
            "FS-04 no table head | Item | Why it is open | Who decides |",
        ),
        ("| owner |", "|  |", "FS-04 table row 1 has no value under Who decides"),
        ("tags: [agents, merge]\n", "", "FS-04 front matter has no tags"),
    ],
)
def test_each_part_of_the_todo_shape_is_checked(tmp_path: Path, old: str, new: str, problem: str) -> None:
    folder = feature(repo(tmp_path), "merge")
    path = folder / "TODO.md"
    path.write_text(path.read_text().replace(old, new, 1))
    assert run(tmp_path) == [f"src/merge/TODO.md: {problem}"]


def test_a_todo_anywhere_needs_an_agents_file_next_to_it(tmp_path: Path) -> None:
    root = repo(tmp_path)
    (root / "docs").mkdir()
    (root / "docs" / "TODO.md").write_text(todo_md("docs", rows=0))
    assert run(root) == ["docs/TODO.md: FS-06 no AGENTS.md in the same folder"]


def test_a_todo_in_a_skipped_folder_is_not_read(tmp_path: Path) -> None:
    root = repo(tmp_path, '[lints]\nskip = ["fixtures"]\n')
    (root / "fixtures").mkdir()
    (root / "fixtures" / "TODO.md").write_text("x")
    assert run(root) == []


def test_fixed_folders_need_an_agents_file(tmp_path: Path) -> None:
    root = repo(tmp_path, '[structure]\nfixed = [".", "docs"]\n')
    (root / "AGENTS.md").write_text(agents_md("project").replace("# project\n", "# Any title\n"))
    assert run(root) == ["docs/AGENTS.md: FS-01 missing"]


def test_tests_beside_accepts_a_test_file_anywhere_in_the_feature(tmp_path: Path) -> None:
    root = repo(tmp_path, '[structure]\ntests = "beside"\n')
    feature(root, "merge", tests="beside")
    assert run(root) == []


def test_tests_off_skips_the_test_check(tmp_path: Path) -> None:
    root = repo(tmp_path, '[structure]\ntests = "off"\n')
    folder = feature(root, "merge")
    (folder / "tests" / "test_a.py").unlink()
    assert run(root) == []


def test_roots_take_glob_patterns(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[structure]\nroots = ["plugins/*/src"]\n')
    src = tmp_path / "plugins" / "one" / "src"
    (src / "pkg").mkdir(parents=True)
    assert run(tmp_path) == [
        "plugins/one/src/AGENTS.md: FS-01 missing",
        "plugins/one/src/pkg/AGENTS.md: FS-01 missing",
        "plugins/one/src/pkg/TODO.md: FS-03 missing",
        "plugins/one/src/pkg: FS-07 no test_*.py file in plugins/one/src/pkg/tests",
    ]


def test_a_repo_without_the_root_folder_has_no_features(tmp_path: Path) -> None:
    assert lint_structure.main(["--root", str(tmp_path)]) == 0


@pytest.mark.parametrize(
    "config", ['[structure]\ntests = "some"\n', "[structure]\nroots = 3\n", '[structure]\nroots = ["../x"]\n']
)
def test_a_bad_setting_exits_two(tmp_path: Path, config: str, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "devkit.toml").write_text(config)
    assert lint_structure.main(["--root", str(tmp_path)]) == 2
    assert "[structure]" in capsys.readouterr().err


def test_the_failing_run_exits_one_and_prints_each_problem(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = repo(tmp_path)
    (root / "src" / "merge").mkdir()
    assert lint_structure.main(["--root", str(root)]) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "src/merge/AGENTS.md: FS-01 missing"
    assert out[-1] == "lint-structure: 3 problems in 1 feature folders"


@pytest.mark.req("FM-12")
def test_frontmatter_kinds_are_checked_only_with_a_frontmatter_table(tmp_path: Path) -> None:
    root = repo(tmp_path, '[structure]\nroots = ["src"]\n')
    folder = feature(root, "merge")
    (folder / "TODO.md").write_text(todo_md("merge", 1).replace("[agents, merge]", "[merge]"))
    before = run(root)
    assert before == []
    (root / "devkit.toml").write_text('[structure]\nroots = ["src"]\n\n[frontmatter]\n')
    assert run(root) == ["src/merge/TODO.md: FS-04 the first tag is not the kind todo"]


@pytest.mark.parametrize("heading", ["root", "my-project"])
def test_the_root_todo_heading_does_not_depend_on_the_clone_folder_name(tmp_path: Path, heading: str) -> None:
    root = repo(tmp_path / "worktree-b7c2")
    (root / "AGENTS.md").write_text(agents_md("root"))
    (root / "TODO.md").write_text(todo_md("root", 1).replace("# TODO: root", f"# TODO: {heading}"))
    assert [p for p in run(root) if p.startswith("TODO.md")] == []


def test_the_root_todo_without_a_todo_heading_fails(tmp_path: Path) -> None:
    root = repo(tmp_path / "clone")
    (root / "AGENTS.md").write_text(agents_md("root"))
    (root / "TODO.md").write_text(todo_md("root", 1).replace("# TODO: root", "# Open items"))
    assert any(p.startswith("TODO.md: FS-04") and "TODO: <name>" in p for p in run(root))
