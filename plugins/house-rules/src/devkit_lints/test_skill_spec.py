from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import skill_spec

pytestmark = pytest.mark.req("HR-32")

GOOD = """plugin = "p"
name = "tool-run"
req = "P-01"
description = "Run the tool on one file. Use when asked to run the tool."
summary = "Run the tool and copy its report."
does = "A command runs the tool. The model copies the report."
steps = ["Run the command.", "Copy the report."]
limits = ["The tool reads one file."]

[[commands]]
module = "devkit_demo.tool"
args = ["--count", "2"]
make_target = "tool-run"
help = "Run the tool on one file"

[reference]
file = "rules.md"
title = "Rules of the tool"
text = "The tool reads one file."

[evals]
trigger = "Run the tool on notes.md."
behaviour = "Run the tool on notes.md and report the result. Change no file."
expect = "Exit code"
judge = "The answer gives the exit code of the run and adds no result of its own."
negative = "What is a tool?"
negative_answer = "The answer explains the word. It does not run the tool."
"""


def _root(tmp_path: Path, spec: str = GOOD) -> Path:
    files = {
        ".claude-plugin/marketplace.json": '{"plugins": [{"name": "p", "source": "./plugins/p"}]}',
        "plugins/p/.claude-plugin/plugin.json": '{"name": "p"}',
        "plugins/p/src/devkit_demo/tool.py": "print('ok')\n",
        "spec.toml": spec,
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    return tmp_path


def test_a_good_spec_loads_with_its_plugin_and_commands(tmp_path: Path) -> None:
    root = _root(tmp_path)
    spec = skill_spec.load(root / "spec.toml", root)
    assert (spec.name, spec.plugin_root, spec.commands[0].module) == (
        "tool-run",
        root / "plugins/p",
        "devkit_demo.tool",
    )
    assert spec.commands[0].module_file == root / "plugins/p/src/devkit_demo/tool.py"
    assert spec.reads_only is True


@pytest.mark.parametrize(
    ("old", "new", "key"),
    [
        ('name = "tool-run"', 'name = "Tool Run"', "name"),
        ('plugin = "p"', 'plugin = "q"', "plugin"),
        ('req = "P-01"', 'req = "p01"', "req"),
        ("Use when asked to run the tool.", "Run it.", "description"),
        ('steps = ["Run the command.", "Copy the report."]', "steps = []", "steps"),
        ('module = "devkit_demo.tool"', 'module = "devkit_demo.gone"', "commands.module"),
        ('module = "devkit_demo.tool"', 'module = "devkit_other.tool"', "commands.module"),
        ('make_target = "tool-run"', 'make_target = "Tool"', "commands.make_target"),
        ('args = ["--count", "2"]', 'args = ["-h"]', "commands.args"),
        ('help = "Run the tool on one file"', 'help = "Run it\\n\\ttouch x"', "commands.help"),
        ('help = "Run the tool on one file"', 'help = "Run $(X)"', "commands.help"),
        ('args = ["--count", "2"]', 'args = "x"', "commands.args"),
        ('args = ["--count", "2"]', f'args = ["{"a" * 101}"]', "commands.args"),
        ('help = "Run the tool on one file"', 'help = ""', "commands.help"),
        ('file = "rules.md"', 'file = "../rules.md"', "reference.file"),
        ('expect = "Exit code"', 'expect = "(Exit"', "evals.expect"),
        ('expect = "Exit code"', 'expect = "(?i)exit code"', "evals.expect"),
        ('negative = "What is a tool?"', 'negative = ""', "evals.negative"),
        ('judge = "The answer', 'judgment = "The answer', "evals.judge"),
    ],
)
def test_a_bad_key_is_refused_with_its_name(tmp_path: Path, old: str, new: str, key: str) -> None:
    root = _root(tmp_path, GOOD.replace(old, new))
    with pytest.raises(skill_spec.SpecError, match=rf"^spec: {key}\b"):
        skill_spec.load(root / "spec.toml", root)


def test_a_spec_that_is_not_toml_is_refused(tmp_path: Path) -> None:
    root = _root(tmp_path, "name = ")
    with pytest.raises(skill_spec.SpecError, match=r"^spec: file not valid TOML"):
        skill_spec.load(root / "spec.toml", root)


def test_a_missing_spec_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(skill_spec.SpecError, match=r"^spec: file cannot read"):
        skill_spec.load(tmp_path / "none.toml", tmp_path)


def test_a_skill_with_no_code_needs_a_written_example(tmp_path: Path) -> None:
    no_code = GOOD.split("[[commands]]")[0] + "[reference]" + GOOD.split("[reference]")[1]
    root = _root(tmp_path, no_code)
    with pytest.raises(skill_spec.SpecError, match=r"^spec: example"):
        skill_spec.load(root / "spec.toml", root)
    root = _root(tmp_path, no_code + '\n[example]\ntitle = "A run"\ntext = "The model writes one line."\n')
    spec = skill_spec.load(root / "spec.toml", root)
    assert spec.commands == ()
    assert spec.example == ("A run", "The model writes one line.")


def test_a_behaviour_prompt_that_may_write_is_not_read_only(tmp_path: Path) -> None:
    root = _root(tmp_path, GOOD.replace(" Change no file.", " Fix it."))
    assert skill_spec.load(root / "spec.toml", root).reads_only is False


def test_a_fixture_table_gives_the_eval_files(tmp_path: Path) -> None:
    root = _root(tmp_path, GOOD + '\n[fixture]\n"notes.md" = "# Notes\\n"\n')
    assert skill_spec.load(root / "spec.toml", root).fixture == (("notes.md", "# Notes\n"),)
    assert skill_spec.load(root / "spec.toml", root).evals["judge"].startswith("The answer")


@pytest.mark.parametrize("rel", ["../out.md", "/etc/out.md", ".git/config", "a/.gitmodules"])
def test_a_fixture_path_outside_the_case_is_refused(tmp_path: Path, rel: str) -> None:
    root = _root(tmp_path, GOOD + f'\n[fixture]\n"{rel}" = "x"\n')
    with pytest.raises(skill_spec.SpecError, match=r"^spec: fixture"):
        skill_spec.load(root / "spec.toml", root)


def test_one_make_target_named_twice_is_refused(tmp_path: Path) -> None:
    twice = GOOD.replace(
        "[reference]",
        '[[commands]]\nmodule = "devkit_demo.tool"\nmake_target = "tool-run"\nhelp = "Again"\n\n[reference]',
    )
    root = _root(tmp_path, twice)
    with pytest.raises(skill_spec.SpecError, match=r"^spec: commands.make_target names one target twice"):
        skill_spec.load(root / "spec.toml", root)
