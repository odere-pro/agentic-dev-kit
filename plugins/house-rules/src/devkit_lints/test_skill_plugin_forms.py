from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import skill_forms
from devkit_lints.skill_lint import plugins
from devkit_lints.test_run_alone import PLUGINS, _alone, _run

pytestmark = pytest.mark.req("R5-C1")

REPO = PLUGINS.parent


def _is_command(path: Path) -> bool:
    return path.is_file() and (
        path.name == "__main__.py" or '__name__ == "__main__"' in path.read_text(encoding="utf-8")
    )


def _module_file(src: Path, module: str) -> Path | None:
    base = src.joinpath(*module.split("."))
    return next((p for p in (base.with_suffix(".py"), base / "__main__.py") if _is_command(p)), None)


def _cases() -> list[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for skill in sorted(PLUGINS.glob("*/skills/*/SKILL.md")):
        plugin = skill.parents[2]
        text = skill.read_text(encoding="utf-8")
        if skill_forms.PLUGIN_FORM not in text:
            continue
        for module in skill_forms.named_modules(text):
            if _module_file(plugin / "src", module) is not None:
                found.add((plugin.name, module))
    return sorted(found)


CASES = _cases()


def test_the_plugin_form_is_found_in_skills_of_several_plugins() -> None:
    assert {"house-rules", "reg-check", "work-log", "eval-kit", "team-build", "pii-guard"} <= {p for p, _ in CASES}


@pytest.mark.parametrize(("plugin", "module"), CASES)
def test_the_module_that_a_skill_names_answers_help_from_its_plugin_folder_alone(
    plugin: str, module: str, tmp_path: Path
) -> None:
    src = _alone(plugin, tmp_path)
    done = _run(["-m", module, "--help"], src)
    assert done.returncode == 0, done.stderr[-400:]


def test_every_skill_of_the_repository_passes_the_form_rule() -> None:
    every = plugins(REPO)
    assert [p for pl in every for p in skill_forms.check_forms(pl, every)] == []
