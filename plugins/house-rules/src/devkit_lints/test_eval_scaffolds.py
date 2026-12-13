from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import eval_scaffolds, skill_lint

pytestmark = pytest.mark.req("HR-31")
ROOT = Path(__file__).resolve().parents[4]
GOOD = eval_scaffolds.LAUNCHER + "\nprint()\n"


def _plugin(tmp_path: Path, script: str, body: str | None) -> Path:
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin/plugin.json").write_text('{"name": "p"}', encoding="utf-8")
    case = tmp_path / "evals/one"
    case.mkdir(parents=True)
    (case / "case.yaml").write_text(f"name: one\ncontext:\n  scaffold_script: {script}\n", encoding="utf-8")
    if body is not None:
        (case / script).write_text(body, encoding="utf-8")
    return tmp_path


def _problems(root: Path) -> list[str]:
    return eval_scaffolds.check(root, skill_lint.plugins(root))


def test_a_python_scaffold_with_the_launcher_passes(tmp_path: Path) -> None:
    assert _problems(_plugin(tmp_path, "scaffold.py", GOOD)) == []


def test_a_shell_scaffold_is_named(tmp_path: Path) -> None:
    root = _plugin(tmp_path, "scaffold.sh", "cp -R fixture/. .\n")
    assert _problems(root) == [
        "evals/one/scaffold.sh: a shell file; write it in Python",
        "p:one: scaffold_script scaffold.sh is not a .py file",
    ]


def test_a_missing_scaffold_is_named(tmp_path: Path) -> None:
    assert _problems(_plugin(tmp_path, "scaffold.py", None)) == ["p:one: scaffold_script scaffold.py does not exist"]


def test_a_scaffold_without_the_launcher_is_named(tmp_path: Path) -> None:
    root = _plugin(tmp_path, "scaffold.py", "import sys\n")
    assert _problems(root) == ["p:one: scaffold.py line 1 is not the launcher line"]


def test_a_scaffold_outside_the_case_folder_is_named(tmp_path: Path) -> None:
    root = _plugin(tmp_path, "../x.py", None)
    (root / "evals/x.py").write_text(GOOD, encoding="utf-8")
    assert _problems(root) == ["p:one: scaffold_script ../x.py is outside the case folder"]


def test_skill_lint_reports_a_shell_scaffold(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _plugin(tmp_path, "scaffold.sh", "true\n")
    assert skill_lint.main(["--root", str(root)]) == 1
    assert "not a .py file" in capsys.readouterr().out


def test_the_repo_scaffolds_pass() -> None:
    assert _problems(ROOT) == []
