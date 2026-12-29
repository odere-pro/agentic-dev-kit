from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from devkit_lints.lint_links import check_file, main

pytestmark = pytest.mark.req("HR-LINKS")

FENCE = "`" * 3


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/guide.md").write_text("# Guide\n", encoding="utf-8")
    (tmp_path / "Makefile").write_text("check: lint test ## gate\nlint:\n\ttrue\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text('[project.optional-dependencies]\ndev = ["x"]\n', encoding="utf-8")
    return tmp_path


def problems(root: Path, text: str, name: str = "README.md") -> list[str]:
    (root / name).write_text(text, encoding="utf-8")
    return [
        p.split(": ", 1)[1] for p in check_file(root, root / name, frozenset({"links", "fences", "commands", "paths"}))
    ]


def test_a_link_to_a_file_that_exists_is_fine(repo: Path) -> None:
    assert problems(repo, "See [the guide](docs/guide.md#start) and [web](https://example.com) and [top](#x).\n") == []


def test_a_broken_link_is_named(repo: Path) -> None:
    assert problems(repo, "See [gone](docs/gone.md).\n") == ["D1 broken link 'docs/gone.md'"]


def test_a_link_inside_inline_code_is_not_checked(repo: Path) -> None:
    assert problems(repo, "Write `[x](nope.md)` like this.\n") == []


def test_a_link_is_read_from_the_folder_of_its_file(repo: Path) -> None:
    assert problems(repo, "Back to [readme](../Makefile).\n", "docs/x.md") == []


def test_an_open_fence_is_named_at_its_line(repo: Path) -> None:
    assert problems(repo, f"text\n\n{FENCE}bash\nmake check\n") == ["D2 code fence opened here is never closed"]


def test_known_make_targets_modules_and_extras_are_fine(repo: Path) -> None:
    body = "make check lint V=1\nuv run python -m json.tool x\nuv sync --extra dev\nls -la\n"
    assert problems(repo, f"{FENCE}bash\n{body}{FENCE}\n") == []


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("make deploy", "D3 make target 'deploy' not in Makefile"),
        ("make lint && make nope", "D3 make target 'nope' not in Makefile"),
        ("uv run python -m no_such_module_x", "D3 module 'no_such_module_x' not found"),
        ("python3 -m no_such_module_x", "D3 module 'no_such_module_x' not found"),
        ("uv run python tools/gone.py", "D3 script 'tools/gone.py' not found"),
        ("uv sync --extra gpu", "D3 extra 'gpu' is not in pyproject.toml"),
    ],
)
def test_a_command_that_points_at_nothing_is_named(repo: Path, line: str, found: str) -> None:
    assert problems(repo, f"{FENCE}sh\n$ {line}\n{FENCE}\n") == [found]


@pytest.mark.parametrize(
    "line",
    [
        "uv run python scripts/<script>.py --out x",
        "python3 <script> data/out.py",
        "python3 tools/<your script>.py",
        "python3 -m <package>.cli",
        "uv sync --extra <extra>",
        "make <target>",
        "make <lint|test>",
        "make lint FILE=<path of the file>",
    ],
)
def test_a_placeholder_in_a_command_is_not_a_name(repo: Path, line: str) -> None:
    assert problems(repo, f"{FENCE}sh\n{line}\n{FENCE}\n") == []


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("make <target> nope", "D3 make target 'nope' not in Makefile"),
        ("make <lint|test> && python3 tools/gone.py", "D3 script 'tools/gone.py' not found"),
        ("python3 tools/gone.py <file>", "D3 script 'tools/gone.py' not found"),
        ("python3 tools/gone.py < in.txt > out.txt", "D3 script 'tools/gone.py' not found"),
        ("python3 tools/gone.py <in.txt >out.txt", "D3 script 'tools/gone.py' not found"),
    ],
)
def test_a_wrong_name_next_to_a_placeholder_or_a_redirect_is_named(repo: Path, line: str, found: str) -> None:
    assert problems(repo, f"{FENCE}sh\n{line}\n{FENCE}\n") == [found]


def test_commands_outside_shell_blocks_are_not_checked(repo: Path) -> None:
    assert problems(repo, f"{FENCE}text\nmake deploy\n{FENCE}\n") == []


def test_a_repo_path_in_inline_code_must_exist(repo: Path) -> None:
    assert problems(repo, "Read `docs/guide.md:3` and `docs/*.md`.\n") == []
    assert problems(repo, "Read `docs/missing.md`.\n") == ["D4 path 'docs/missing.md' does not exist"]


@pytest.mark.parametrize("span", ["scripts/x.py", "a/b", "docs/<name>.md", "src.module", "http://x/y"])
def test_spans_that_do_not_start_at_a_repo_folder_are_not_paths(repo: Path, span: str) -> None:
    assert problems(repo, f"Use `{span}`.\n") == []


@pytest.mark.parametrize(
    "span", ["/v1/runs", "/app/data/", "../x", "../../other/x.md", "/srv/shots/*/*.png", "/*/x", "/srv/**/x.png"]
)
def test_a_path_outside_the_repo_is_skipped_and_the_next_path_is_checked(repo: Path, span: str) -> None:
    text = f"Copy `{span}`, then read `docs/missing.md`.\n"
    assert problems(repo, text) == ["D4 path 'docs/missing.md' does not exist"]


def test_a_parent_path_is_read_from_the_folder_of_its_file(repo: Path) -> None:
    (repo / "docs/api").mkdir()
    text = "Read `../guide.md`, `../../docs/guide.md`, `../../docs/*.md` and `../other/x.md`.\n"
    assert problems(repo, text, "docs/api/x.md") == []
    gone = "Read `../../docs/missing.md`.\n"
    assert problems(repo, gone, "docs/api/x.md") == ["D4 path '../../docs/missing.md' does not exist"]


def test_a_parent_path_that_leaves_the_repo_is_skipped(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (tmp_path / "sibling").mkdir()
    assert problems(root, "Read `../sibling/missing.md`.\n") == []


@pytest.fixture
def glob_of_python_312(monkeypatch: pytest.MonkeyPatch) -> None:
    real = Path.glob

    def strict(self: Path, pattern: str) -> Iterator[Path]:
        if any("**" in part and part != "**" for part in pattern.split("/")):
            raise ValueError("Invalid pattern: '**' can only be an entire path component")
        return iter(real(self, pattern))

    monkeypatch.setattr(Path, "glob", strict)


@pytest.mark.usefixtures("glob_of_python_312")
def test_a_double_star_inside_a_name_counts_as_one_star(repo: Path) -> None:
    assert problems(repo, "Read `docs/**.md`, `docs/***` and `docs/**/*.md`.\n") == []
    assert problems(repo, "Read `docs/**.txt`.\n") == ["D4 path 'docs/**.txt' does not exist"]


def test_checks_can_be_turned_off_in_the_settings(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "devkit.toml").write_text('[lints]\nlink_checks = ["fences"]\n', encoding="utf-8")
    (repo / "README.md").write_text("[gone](gone.md) `docs/gone.md`\n", encoding="utf-8")
    assert main(["--root", str(repo)]) == 0
    assert capsys.readouterr().out.strip().endswith("lint-links: 0 problems in 2 files")


def test_main_names_each_problem_and_exits_one(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "README.md").write_text("[gone](gone.md)\n", encoding="utf-8")
    assert main(["--root", str(repo)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "README.md:1: D1 broken link 'gone.md'",
        "lint-links: 1 problems in 2 files",
    ]


def test_an_unknown_check_name_exits_two(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "devkit.toml").write_text('[lints]\nlink_checks = ["spelling"]\n', encoding="utf-8")
    assert main(["--root", str(repo)]) == 2
    assert "link_checks" in capsys.readouterr().err
