from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pytest

from devkit_lints import lint_frontmatter
from devkit_lints.lint_frontmatter import glob_regex, main

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "frontmatter"
MARKER = "ZEBRAWORD"


class FakeGit:
    def __init__(self, files: dict[str, str]) -> None:
        self.files = files

    def show(self, ref: str, rel: str) -> str | None:
        return self.files.get(rel)

    def first_time(self, rel: str) -> datetime | None:
        return None

    def has_ref(self, ref: str) -> bool:
        return ref == "main"


def lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


@pytest.mark.req("FM-01")
def test_frontmatter_lint_good_tree_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(FIXTURES / "good")]) == 0
    assert lines(capsys) == ["lint-frontmatter: 0 problems in 4 files"]


@pytest.mark.req("FM-01")
def test_frontmatter_lint_bad_tree_gives_each_code_and_no_body(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(FIXTURES / "bad")]) == 1
    out = lines(capsys)
    found: dict[str, set[str]] = {line.split(": ")[0]: set() for line in out[:-1]}
    for line in out[:-1]:
        found[line.split(": ")[0]].add(line.split(": ")[1].split(" ")[0])
    assert found == {
        "fb01-none.md": {"FB-01"},
        "fb02-keys.md": {"FB-02"},
        "fb03-quotes.md": {"FB-03"},
        "fb03-long.md": {"FB-03"},
        "fb03-same-a.md": {"FB-03"},
        "fb03-same-b.md": {"FB-03"},
        "fb04-tags.md": {"FB-04"},
        "src/alpha/AGENTS.md": {"FB-05"},
        "fb06-offset.md": {"FB-06"},
        "fb06-date.md": {"FB-06"},
    }
    assert out[-1] == "lint-frontmatter: 12 problems in 10 files"
    assert MARKER not in "\n".join(out)


@pytest.mark.req("FM-02")
def test_frontmatter_lint_checks_the_description_style(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "devkit.toml").write_text("[lints]\nste_level = 1\n\n[frontmatter]\n")
    (tmp_path / "a.md").write_text(
        '---\ndescription: "You should read it."\ntags: [readme]\ntimestamp: 2026-12-08T15:23:51Z\n---\n\n# A\n'
    )
    assert main(["--root", str(tmp_path)]) == 1
    assert lines(capsys)[0] == "a.md: FB-03 the description fails ST-05"
    (tmp_path / "devkit.toml").write_text("[lints]\nste_level = 7\n\n[frontmatter]\n")
    assert main(["--root", str(tmp_path)]) == 2


@pytest.mark.req("FM-06")
def test_frontmatter_lint_base_finds_a_changed_timestamp(capsys: pytest.CaptureFixture[str]) -> None:
    good = FIXTURES / "good"
    readme = (good / "README.md").read_text()
    adr = (good / "docs/adr/0001-one-store.md").read_text()
    git = FakeGit(
        {
            "README.md": readme.replace("2026-12-08T15:23:51Z", "2026-12-01T00:00:00Z"),
            "docs/adr/0001-one-store.md": adr,
            "src/alpha/TODO.md": "# no block\n",
        }
    )
    assert main(["--root", str(good), "--base", "main"], git=git) == 1
    assert lines(capsys) == [
        "README.md: FB-07 the timestamp changed after main",
        "lint-frontmatter: 1 problems in 4 files",
    ]


@pytest.mark.req("FM-07")
def test_frontmatter_lint_same_description_is_one_finding_for_each_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "devkit.toml").write_text("[frontmatter]\n")
    block = '---\ndescription: "Same."\ntags: [readme]\ntimestamp: 2026-12-08T15:23:51Z\n---\n\n# A\n'
    for name in ("a.md", "b.md", "c.md"):
        (tmp_path / name).write_text(block)
    assert main(["--root", str(tmp_path)]) == 1
    out = lines(capsys)
    assert out[0] == "a.md: FB-03 the description is the same as in b.md, c.md"
    assert len(out) == 4


@pytest.mark.req("FM-08")
def test_frontmatter_lint_skips_exempt_files_and_is_off_without_a_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    shutil.copytree(FIXTURES / "good", tmp_path / "good")
    root = tmp_path / "good"
    for rel in ("agents/x.md", "commands/y.md", ".github/pull_request_template.md", "deep/skills/z/SKILL.md"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("# no block\n")
    assert main(["--root", str(root)]) == 0
    (root / "devkit.toml").write_text('[frontmatter]\nexempt = []\nscopes = ["docs"]\n')
    assert main(["--root", str(root)]) == 1
    capsys.readouterr()
    (root / "devkit.toml").write_text("[lints]\nste_level = 1\n")
    assert main(["--root", str(root)]) == 0
    assert lines(capsys) == ["lint-frontmatter: off, devkit.toml has no [frontmatter] table"]


@pytest.mark.req("FM-08")
def test_frontmatter_glob_follows_folder_bounds() -> None:
    assert glob_regex("**/SKILL.md").match("SKILL.md")
    assert glob_regex("**/SKILL.md").match("a/b/SKILL.md")
    assert not glob_regex("**/agents/*.md").match("agents/a/b.md")
    assert glob_regex("doc?.md").match("doc1.md")
    assert not glob_regex(".github/x.md").match("agithub/x.md")
    assert glob_regex("docs/**").match("docs/deep/z.md")
    assert glob_regex("docs/**").match("docs/z.md")
    assert not glob_regex("docs/**").match("docsx/z.md")
    assert glob_regex("**").match("a/b.md")


@pytest.mark.req("FM-04")
def test_frontmatter_lint_feature_of_takes_the_nearest_folder(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text('[structure]\nroots = ["src", "src/alpha"]\n\n[frontmatter]\n')
    (tmp_path / "src/alpha/beta").mkdir(parents=True)
    scope = lint_frontmatter.load_scope(tmp_path)
    assert scope is not None
    assert lint_frontmatter.feature_of(scope, "src/alpha/beta/x.md") == "beta"
    assert lint_frontmatter.feature_of(scope, "src/alpha/x.md") == "alpha"
    assert lint_frontmatter.feature_of(scope, "docs/x.md") is None


@pytest.mark.req("FM-06")
def test_frontmatter_lint_base_that_does_not_resolve_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(FIXTURES / "good"), "--base", "gone"], git=FakeGit({})) == 2
    assert "the git ref gone does not resolve" in capsys.readouterr().err
