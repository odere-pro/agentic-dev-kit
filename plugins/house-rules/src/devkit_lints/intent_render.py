"""Markdown page of the test intent report: one section per Must, one row per test."""

from __future__ import annotations

from dataclasses import dataclass

FLAG_CALL_COUNT = "call count"
FLAG_PRIVATE = "private helper"
SHOWN_ASSERTS, SHOWN_ENTRIES, ASSERT_WIDTH = 2, 3, 70
NO_TEST = "no test"
NO_ENTRY = "none found"


@dataclass(frozen=True)
class IntentRow:
    req_ids: frozenset[str]
    path: str
    name: str
    entry_points: tuple[str, ...]
    asserts: tuple[str, ...]
    flags: tuple[str, ...]


def cell(text: str) -> str:
    return text.replace("|", "/").replace("\n", " ")


def clip(text: str) -> str:
    return text if len(text) <= ASSERT_WIDTH else text[: ASSERT_WIDTH - 3] + "..."


def assert_cell(asserts: tuple[str, ...]) -> str:
    if not asserts:
        return "no assert"
    shown = "; ".join(f"`{cell(clip(a))}`" for a in asserts[:SHOWN_ASSERTS])
    extra = len(asserts) - SHOWN_ASSERTS
    return f"{len(asserts)}: {shown}" + (f"; +{extra} more" if extra > 0 else "")


def entry_cell(names: tuple[str, ...]) -> str:
    if not names:
        return NO_ENTRY
    shown = ", ".join(f"`{n}`" for n in names[:SHOWN_ENTRIES])
    extra = len(names) - SHOWN_ENTRIES
    return shown + (f" +{extra} more" if extra > 0 else "")


def row_line(row: IntentRow) -> str:
    flags = ", ".join(row.flags) if row.flags else "-"
    return f"| `{row.path}::{row.name}` | {entry_cell(row.entry_points)} | {assert_cell(row.asserts)} | {flags} |"


def section(req: dict[str, str], rows: list[IntentRow]) -> list[str]:
    lines = [f"## {req['id']}", ""]
    lines += [f"- Given: {req.get('given', '')}", f"- When: {req.get('when', '')}", f"- Then: {req.get('then', '')}"]
    if not rows:
        return [*lines, f"- Tests: {NO_TEST}", ""]
    lines += [f"- Tests: {len(rows)}", "", "| Test | Entry point | Asserts | Flag |", "|---|---|---|---|"]
    return [*lines, *(row_line(r) for r in rows), ""]


def render(app: str, musts: list[dict[str, str]], rows: list[IntentRow]) -> str:
    by_id = {m["id"]: sorted((r for r in rows if m["id"] in r.req_ids), key=lambda r: (r.path, r.name)) for m in musts}
    missing = sum(1 for found in by_id.values() if not found)
    flagged = len({(r.path, r.name) for found in by_id.values() for r in found if r.flags})
    head = [
        f"# Test intent: {app}",
        "",
        f"**Bottom line:** {len(musts)} Musts, {len(musts) - missing} with a test, {missing} with {NO_TEST}. "
        f"{flagged} tests carry a flag.",
        "",
        f"Run `python -m devkit_lints.intent --app {app}` to write this page again. Do not edit it by hand. "
        f"The source is the acceptance file of the app and the tests marked `@pytest.mark.req`. "
        "The page shows asserts with every string masked.",
        "",
        f"- Flag `{FLAG_CALL_COUNT}`: the test asserts how often code ran, not what it did.",
        f"- Flag `{FLAG_PRIVATE}`: the test uses a name of the product code that starts with an underscore.",
        "",
    ]
    body = [line for must in musts for line in section(must, by_id[must["id"]])]
    return "\n".join([*head, *body]).rstrip() + "\n"
