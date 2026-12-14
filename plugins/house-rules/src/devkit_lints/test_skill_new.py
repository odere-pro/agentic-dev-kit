from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from devkit_lints import eval_snapshot, skill_lint, skill_new, skill_standard

pytestmark = pytest.mark.req("HR-33")

SKILL = "plugins/p/skills/tool-run"
TEST_FILE = "plugins/p/src/devkit_demo/test_skill_example_tool_run.py"


def _new(root: Path, *extra: str) -> int:
    return skill_new.main(["--spec", str(root / "spec.toml"), "--root", str(root), *extra])


def _lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_a_new_skill_passes_every_skill_check_with_no_hand_edit(
    marketplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _new(marketplace) == 0
    out = _lines(capsys)
    assert out[-1] == "skill-new: p:tool-run, 0 checks failed"
    assert {"PASS skill-standard", "PASS lint-style"} <= set(out)
    assert skill_lint.main(["--root", str(marketplace)]) == 0
    assert skill_standard.main(["--root", str(marketplace), "--skill", "p:tool-run"]) == 0


def test_the_new_skill_has_each_file_of_the_standard(marketplace: Path) -> None:
    _new(marketplace)
    files = {p.relative_to(marketplace).as_posix() for p in marketplace.rglob("*") if p.is_file()}
    assert {
        f"{SKILL}/SKILL.md",
        f"{SKILL}/README.md",
        f"{SKILL}/references/rules.md",
        f"{SKILL}/examples/tool.md",
        TEST_FILE,
        "plugins/p/evals/tool-run-trigger/prompt.md",
        "plugins/p/evals/tool-run-trigger/graders/used.md",
        "plugins/p/evals/tool-run-behaviour/case.yaml",
        "plugins/p/evals/tool-run-behaviour/scaffold.py",
        "plugins/p/evals/tool-run-behaviour/graders/judge.md",
        "plugins/p/evals/tool-run-behaviour/fixture/README.md",
        "plugins/p/evals/tool-run-no-trigger/prompt.md",
        "plugins/p/evals/tool-run-no-trigger/graders/not-used.md",
        "plugins/p/evals/tool-run-no-trigger/graders/answer.md",
    } <= files


def test_the_example_holds_the_real_output_and_its_test_passes(marketplace: Path) -> None:
    _new(marketplace)
    text = (marketplace / SKILL / "examples/tool.md").read_text(encoding="utf-8")
    assert "```text\ntool: 2 files, 0 findings\n```" in text
    assert "Exit code: 0." in text
    found = importlib.util.spec_from_file_location("generated_example_test", marketplace / TEST_FILE)
    assert found is not None and found.loader is not None
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    for example, name, args in module.RUNS:
        module.test_the_example_holds_the_real_output_of_the_command(example, name, args)


def test_the_example_test_fails_when_the_example_drifts(marketplace: Path) -> None:
    _new(marketplace)
    page = marketplace / SKILL / "examples/tool.md"
    page.write_text(page.read_text(encoding="utf-8").replace("2 files", "3 files"), encoding="utf-8")
    found = importlib.util.spec_from_file_location("drifted_example_test", marketplace / TEST_FILE)
    assert found is not None and found.loader is not None
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    with pytest.raises(AssertionError):
        module.test_the_example_holds_the_real_output_of_the_command(*module.RUNS[0])


def test_the_make_target_goes_to_the_makefile_part_once(marketplace: Path) -> None:
    _new(marketplace)
    _new(marketplace)
    mk = (marketplace / "docs/devkit.mk").read_text(encoding="utf-8")
    assert mk.count("tool-run: ## Run the tool on the project") == 1
    assert "\t$(DEVKIT_PYTHON) -m devkit_demo.tool $(ARGS)" in mk


def test_a_second_run_keeps_every_file(marketplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _new(marketplace)
    capsys.readouterr()
    assert _new(marketplace) == 0
    out = _lines(capsys)
    assert [line for line in out if line.startswith(("WRITE", "PLAN"))] == []
    assert f"KEEP {SKILL}/SKILL.md" in out


def test_an_upgrade_writes_only_the_missing_files(marketplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _new(marketplace)
    (marketplace / SKILL / "README.md").unlink()
    shutil.rmtree(marketplace / "plugins/p/evals/tool-run-no-trigger")
    capsys.readouterr()
    assert _new(marketplace) == 0
    written = sorted(line for line in _lines(capsys) if line.startswith("WRITE"))
    assert written == [
        "WRITE plugins/p/evals/tool-run-no-trigger/graders/answer.md",
        "WRITE plugins/p/evals/tool-run-no-trigger/graders/not-used.md",
        "WRITE plugins/p/evals/tool-run-no-trigger/prompt.md",
        f"WRITE {SKILL}/README.md",
    ]


def test_an_upgrade_reports_what_the_model_must_still_write(
    marketplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _new(marketplace)
    readme = marketplace / SKILL / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("## Limits", "## Notes"), encoding="utf-8")
    capsys.readouterr()
    assert _new(marketplace) == 1
    assert "FAIL skill-standard: README.md has no heading '## Limits'" in _lines(capsys)


def test_a_dry_run_writes_nothing(marketplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _new(marketplace, "--dry-run") == 0
    assert f"PLAN {SKILL}/SKILL.md" in _lines(capsys)
    assert not (marketplace / SKILL).exists()
    assert "tool-run" not in (marketplace / "docs/devkit.mk").read_text(encoding="utf-8")


def test_a_bad_spec_exits_two_and_names_the_key(marketplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = marketplace / "spec.toml"
    spec.write_text(spec.read_text(encoding="utf-8").replace('req = "P-01"', 'req = "x"'), encoding="utf-8")
    assert _new(marketplace) == 2
    assert capsys.readouterr().err.startswith("spec: req")


def test_words_that_break_the_style_rules_fail_the_run(marketplace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = marketplace / "spec.toml"
    spec.write_text(spec.read_text(encoding="utf-8").replace("Run the command.", "You should run it."), "utf-8")
    assert _new(marketplace) == 1
    assert any(line.startswith("FAIL lint-style:") for line in _lines(capsys))


def test_a_skill_with_no_code_gets_a_written_example_and_no_test(
    marketplace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = marketplace / "spec.toml"
    text = spec.read_text(encoding="utf-8")
    head, tail = text.split("[[commands]]")
    no_code = head + "[reference]" + tail.split("[reference]")[1].replace(" Change no file.", " Answer in text.")
    spec.write_text(
        no_code + '\n[example]\ntitle = "A run"\ntext = "The model reads the rules and answers."\n', "utf-8"
    )
    assert _new(marketplace) == 0, _lines(capsys)
    assert "No code." in (marketplace / SKILL / "README.md").read_text(encoding="utf-8")
    assert (marketplace / SKILL / "examples/run.md").is_file()
    assert not (marketplace / TEST_FILE).exists()


def test_a_new_behaviour_case_in_this_repo_gets_its_scaffold_snapshot(
    marketplace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    snapshot = marketplace / "trees.json"
    snapshot.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(eval_snapshot, "PLUGINS", marketplace / "plugins")
    monkeypatch.setattr(eval_snapshot, "SNAPSHOT", snapshot)
    assert _new(marketplace, "--dry-run") == 0
    assert "PLAN trees.json" in _lines(capsys)
    assert _new(marketplace) == 0
    assert "WRITE trees.json" in _lines(capsys)
    tree = json.loads(snapshot.read_text(encoding="utf-8"))["p/tool-run-behaviour"]
    assert tree["files"]["devkit_demo"] == "link:p/src/devkit_demo"
    assert tree["git"]["status"] == ""


def test_a_scaffold_that_fails_is_a_failed_check(
    marketplace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    snapshot = marketplace / "trees.json"
    snapshot.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(eval_snapshot, "PLUGINS", marketplace / "plugins")
    monkeypatch.setattr(eval_snapshot, "SNAPSHOT", snapshot)
    case = marketplace / "plugins/p/evals/tool-run-behaviour"
    case.mkdir(parents=True)
    (case / "case.yaml").write_text("context:\n  scaffold_script: scaffold.py\n", encoding="utf-8")
    (case / "scaffold.py").write_text("exit 3\n", encoding="utf-8")
    assert _new(marketplace) == 1
    assert any(
        line.startswith("FAIL eval-snapshot: p/tool-run-behaviour: the scaffold failed") for line in _lines(capsys)
    )


def test_an_example_command_that_runs_too_long_writes_nothing(
    marketplace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(skill_new, "TIMEOUT_S", 0.0001)
    assert _new(marketplace) == 2
    assert "nothing was written" in capsys.readouterr().err
    assert not (marketplace / SKILL).exists()
