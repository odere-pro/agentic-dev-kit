from __future__ import annotations

from pathlib import Path

import pytest

from devkit_context import pack as pack_module
from devkit_context.index import entry_of
from devkit_context.pack import RECORD_NOTE, Tree, pack, plan
from devkit_lints.structure_tables import feature_map

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "context" / "good"


def layers(paths: list[str], req: str | None = None, budget: int = 600, records: bool = False) -> list[tuple[str, str]]:
    return [(r.layer, r.path) for r in pack(GOOD, paths, req, budget, records).rows]


@pytest.mark.req("CS-07")
def test_the_pack_follows_the_steps_in_order() -> None:
    assert layers(["src/alpha/one.py"]) == [
        ("L0", "AGENTS.md"),
        ("L2", "src/alpha/AGENTS.md"),
        ("L2", "src/AGENTS.md"),
        ("L2", "src/alpha/TODO.md"),
        ("L2", "src/beta/AGENTS.md"),
        ("L3", "docs/design/alpha.md"),
        ("L3", "docs/adr/0001-one-store.md"),
    ]


@pytest.mark.req("CS-07")
def test_a_requirement_doc_ranks_first_and_no_path_repeats() -> None:
    rows = layers(["src/alpha/one.py", "src/alpha/AGENTS.md"], req="AL-01")
    l3 = [p for layer, p in rows if layer == "L3"]
    assert l3 == ["docs/adr/0001-one-store.md", "docs/spec/orders.md", "docs/design/alpha.md"]
    assert len(rows) == len({p for _, p in rows})


@pytest.mark.req("CS-08")
def test_the_budget_keeps_l0_and_l2_and_moves_l3_out() -> None:
    big = "\n".join(["x"] * 700)
    head = '---\ndescription: "D."\ntags: [design, alpha]\ntimestamp: 2026-12-01T10:00:00Z\n---\n\n'
    entries = {
        "AGENTS.md": entry_of("AGENTS.md", "# Root\n"),
        "src/alpha/AGENTS.md": entry_of("src/alpha/AGENTS.md", "# alpha\n"),
        "docs/big.md": entry_of("docs/big.md", head + big),
        "docs/small.md": entry_of("docs/small.md", head + "x\n"),
    }
    result = plan(Tree(entries, ("src",)), ["src/alpha/one.py"], None, 600, False)
    assert [r.path for r in result.rows] == ["AGENTS.md", "src/alpha/AGENTS.md", "docs/small.md"]
    assert [(r.path, why) for r, why in result.not_loaded] == [("docs/big.md", "budget")]
    tight = plan(Tree(entries, ("src",)), ["src/alpha/one.py"], None, 0, False)
    assert [r.layer for r in tight.rows] == ["L0", "L2"]


@pytest.mark.req("CS-09")
def test_records_join_only_with_the_flag_and_carry_the_note() -> None:
    assert "docs/records/2026-12-01-run.md" not in [p for _, p in layers(["src/alpha/one.py"])]
    rows = pack(GOOD, ["src/alpha/one.py"], None, 600, True).rows
    notes = {r.path: r.note for r in rows}
    assert notes["docs/records/2026-12-01-run.md"] == RECORD_NOTE


@pytest.mark.req("CS-10")
def test_a_path_outside_the_feature_roots_gives_l0_and_parent_docs() -> None:
    assert layers(["docs/adr/new.md"]) == [("L0", "AGENTS.md")]
    assert layers(["src/top.py"]) == [("L0", "AGENTS.md"), ("L2", "src/AGENTS.md")]


@pytest.mark.req("CS-07")
def test_the_pack_uses_the_shared_feature_map_parser() -> None:
    assert not hasattr(pack_module, "feature_map")


@pytest.mark.req("CS-07")
def test_feature_map_reads_the_imports_column() -> None:
    head = "| Feature | What it does | Imports |\n|---|---|---|\n"
    text = head + "| `a` | A | `b`, `c` |\n| b | B | none |\n\nx\n| c | C | d |\n"
    assert feature_map(text) == {"a": {"b", "c"}, "b": set()}


@pytest.mark.req("CS-07")
def test_a_folder_path_gives_the_folder_doc_first() -> None:
    assert layers(["src/alpha"])[:3] == layers(["src/alpha/one.py"])[:3]
    assert layers(["."]) == [("L0", "AGENTS.md")]


@pytest.mark.req("CS-07")
def test_a_todo_without_open_items_is_not_an_l3_row() -> None:
    rows = layers(["src/beta/two.py"], budget=2000)
    assert "src/beta/TODO.md" not in [p for _, p in rows]
    assert all(not p.endswith(("AGENTS.md", "TODO.md")) for layer, p in rows if layer == "L3")


@pytest.mark.req("CS-08")
def test_a_small_l3_row_after_a_big_one_still_fits() -> None:
    head = '---\ndescription: "D."\ntags: [design, alpha]\ntimestamp: 2026-12-01T10:00:00Z\n---\n\n'
    entries = {
        "AGENTS.md": entry_of("AGENTS.md", "# Root\n"),
        "docs/a-big.md": entry_of("docs/a-big.md", head + "x\n" * 700),
        "docs/b-small.md": entry_of("docs/b-small.md", head + "x\n"),
    }
    result = plan(Tree(entries, ("src",)), ["src/alpha/one.py"], None, 600, False)
    assert [r.path for r in result.rows] == ["AGENTS.md", "docs/b-small.md"]
    assert [r.path for r, _ in result.not_loaded] == ["docs/a-big.md"]


@pytest.mark.req("CS-07")
def test_each_path_gives_its_own_folder_before_the_parents() -> None:
    rows = layers(["src/alpha/one.py", "src/beta/two.py"])
    l2 = [p for layer, p in rows if layer == "L2"]
    assert l2[:3] == ["src/alpha/AGENTS.md", "src/beta/AGENTS.md", "src/AGENTS.md"]
