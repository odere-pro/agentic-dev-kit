"""RC-24 to RC-27: the AI inventory page, its findings, and the Tools section of the skills."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from devkit_regcheck import ai_inventory, skills

USE = (
    'ROLE = "extract"\n\n\nasync def {name}(gateway):\n'
    '    return await gateway.run(ROLE, instructions="", user_text="", output_type=dict)\n'
)
Edit = Callable[[dict[str, Any]], None]


def _edit(root: Path, edit: Edit) -> None:
    path = root / "models.yaml"
    data = yaml.safe_load(path.read_text())
    edit(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _refresh(root: Path) -> int:
    return ai_inventory.main(["--root", str(root), "--write"])


def _page(root: Path) -> str:
    return (root / "docs/ai-inventory.md").read_text(encoding="utf-8")


def _rows(page: str) -> list[str]:
    return [line for line in page.splitlines() if line.startswith("| ") and "---" not in line][1:]


@pytest.fixture
def fresh(repo: Path) -> Path:
    (repo / "demo_gate/use.py").write_text(USE.format(name="one"), encoding="utf-8")
    assert _refresh(repo) == 0
    return repo


@pytest.mark.req("RC-24")
def test_inventory_module_imports_no_other_plugin_and_no_app_package() -> None:
    text = Path(ai_inventory.__file__).read_text(encoding="utf-8")
    imports = re.findall(r"^(?:from|import)\s+([\w.]+)", text, re.M)
    allowed = {"__future__", "argparse", "ast", "sys", "dataclasses", "pathlib", "typing", "urllib", "yaml", "pydantic"}
    assert {i.split(".")[0] for i in imports} <= allowed | {"devkit_config", "devkit_regcheck"}
    assert "pydantic_ai" not in text


@pytest.mark.req("RC-24")
def test_inventory_ignores_unknown_keys_of_the_models_file(fresh: Path) -> None:
    _edit(fresh, lambda data: data["models"]["local/fake-a"].update(price={"anything": 1}, settings={"x": 2}))
    assert ai_inventory.main(["--root", str(fresh)]) == 0


@pytest.mark.req("RC-25")
def test_inventory_page_has_one_row_per_chain_with_models_in_order(fresh: Path) -> None:
    (row,) = [r for r in _rows(_page(fresh)) if r.startswith("| extract |")]
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert cells[1] == "1"
    assert cells[2] == "local/fake-a > cloud/fake-b > local/fake-c"
    assert cells[3] == "local > cloud > local"
    assert cells[4] == "open > closed > open"
    assert cells[5] == "local > cloud zdr > local"
    assert cells[6] == "tech lead"


@pytest.mark.req("RC-25")
def test_inventory_route_data_class_overrides_the_derived_one(fresh: Path) -> None:
    _edit(fresh, lambda data: data["routes"]["cloud"].update(data_class="synthetic only"))
    assert _refresh(fresh) == 0
    assert "local > synthetic only > local" in _page(fresh)


@pytest.mark.req("RC-25")
def test_inventory_role_without_chains_gets_one_row_for_its_primary(fresh: Path) -> None:
    def edit(data: dict[str, Any]) -> None:
        data["roles"]["judge"] = {"primary": "cloud/fake-b", "owner": "qa"}

    _edit(fresh, edit)
    assert _refresh(fresh) == 0
    (row,) = [r for r in _rows(_page(fresh)) if r.startswith("| judge |")]
    assert "cloud/fake-b" in row and "| qa |" in row


@pytest.mark.req("RC-25")
def test_inventory_second_chain_adds_one_row(fresh: Path) -> None:
    before = len(_rows(_page(fresh)))
    _edit(fresh, lambda data: data["roles"]["extract"]["chains"].update({"2": {"models": ["local/fake-c"]}}))
    assert _refresh(fresh) == 0
    assert len(_rows(_page(fresh))) == before + 1


@pytest.mark.req("RC-26")
def test_inventory_role_without_owner_exits_1(fresh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _edit(fresh, lambda data: data["roles"]["extract"].pop("owner"))
    assert _refresh(fresh) == 1
    assert "no owner" in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_chain_ref_not_in_models_exits_1(fresh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _edit(fresh, lambda data: data["roles"]["extract"]["chains"]["1"]["models"].append("ghost"))
    assert _refresh(fresh) == 1
    assert "ghost" in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_open_weights_not_set_exits_1(fresh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _edit(fresh, lambda data: data["models"]["cloud/fake-b"].pop("heritage"))
    assert _refresh(fresh) == 1
    assert "open_weights" in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_call_site_with_an_unknown_role_exits_1(fresh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (fresh / "demo_gate/odd.py").write_text(USE.replace("extract", "nope").format(name="odd"), encoding="utf-8")
    assert _refresh(fresh) == 1
    assert "unknown role" in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_provider_import_outside_the_factory_exits_1(fresh: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (fresh / "demo_gate/bad.py").write_text("import openai\n", encoding="utf-8")
    assert _refresh(fresh) == 1
    assert "outside the gateway factory" in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_provider_import_in_the_factory_is_allowed(fresh: Path) -> None:
    (fresh / "demo_gate/factory.py").write_text("import openai\n", encoding="utf-8")
    assert _refresh(fresh) == 0


@pytest.mark.req("RC-26")
def test_inventory_stale_page_exits_1(fresh: Path) -> None:
    assert ai_inventory.main(["--root", str(fresh)]) == 0
    (fresh / "docs/ai-inventory.md").write_text("old\n", encoding="utf-8")
    assert ai_inventory.main(["--root", str(fresh)]) == 1


@pytest.mark.req("RC-26")
def test_inventory_write_refuses_when_another_finding_exists(fresh: Path) -> None:
    (fresh / "docs/ai-inventory.md").write_text("old\n", encoding="utf-8")
    _edit(fresh, lambda data: data["roles"]["extract"].pop("owner"))
    assert _refresh(fresh) == 1
    assert _page(fresh) == "old\n"


@pytest.mark.req("RC-26")
@pytest.mark.parametrize("text", ["roles: [oops\n", "- a\n- b\n", "roles: {extract: {chains: {1: {models: []}}}}\n"])
def test_inventory_bad_models_file_exits_2(fresh: Path, text: str, capsys: pytest.CaptureFixture[str]) -> None:
    (fresh / "models.yaml").write_text(text, encoding="utf-8")
    assert ai_inventory.main(["--root", str(fresh)]) == 2
    assert "Traceback" not in capsys.readouterr().out


@pytest.mark.req("RC-26")
def test_inventory_missing_models_file_exits_2(fresh: Path) -> None:
    (fresh / "models.yaml").unlink()
    assert ai_inventory.main(["--root", str(fresh)]) == 2


@pytest.mark.req("RC-26")
def test_inventory_demo_page_is_current(repo: Path) -> None:
    assert ai_inventory.main(["--root", str(repo)]) == 0


@pytest.mark.req("RC-27")
def test_inventory_ai_act_skill_names_the_command_in_a_tools_section() -> None:
    text = skills.render("ai-act")
    assert "## Tools" in text and "python -m devkit_regcheck.ai_inventory" in text
    assert "## Tools" not in skills.render("gdpr")


@pytest.mark.req("RC-27")
def test_inventory_skill_files_match_the_render() -> None:
    assert skills.stale() == []
