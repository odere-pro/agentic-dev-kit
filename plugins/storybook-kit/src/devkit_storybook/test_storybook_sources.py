from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from devkit_storybook import sources
from devkit_storybook.citations import claims
from devkit_storybook.conftest import Write

pytestmark = pytest.mark.req("SK-06")

RECORD = '[record]\nstorybook = "11.0.8"\nread = "2026-12-22"\ndocs = "https://example.com/guide"\n'
SOURCE = {
    "id": "SB-101",
    "url": "https://example.com/a",
    "holds": "11.0+",
    "read": "2026-12-22",
    "status": "stable",
    "how": "read",
}
FENCE = "`" * 3


def _toml(*entries: dict[str, str], record: str = RECORD) -> str:
    tables = ["[[source]]\n" + "".join(f'{key} = "{value}"\n' for key, value in entry.items()) for entry in entries]
    return "\n".join([record, *tables])


def _plugin(write: Write, toml: str, text: str) -> Path:
    return write({"references/sources.toml": toml, "references/a.md": text})


def _run(root: Path, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, list[str]]:
    code = sources.main(["--root", str(root), *args])
    return code, capsys.readouterr().out.splitlines()


def test_cited_references_pass(write: Write, capsys: pytest.CaptureFixture[str]) -> None:
    text = "# A\n\nText needs no cite.\n\n- One fact. [SB-101]\n- Two facts\n  on two lines. [SB-101, SB-102]\n"
    root = _plugin(write, _toml(SOURCE, {**SOURCE, "id": "SB-102"}), text)
    write({"skills/x/references/b.md": "| A | B |\n|---|---|\n| a | b [SB-101] |\n"})
    assert _run(root, capsys) == (0, ["sources: 0 findings in 2 sources and 2 references"])


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        ("- a fact\n", [1]),
        ("- a [SB-101]\n  - nested\n", [2]),
        ("- a\n\ntext [SB-101]\n", [1]),
        ("| A |\n|---|\n| a |\n| b [SB-101] |\n", [3]),
        ("---\ntags:\n- a\n---\n- b\n", [5]),
        ("## Read next\n\n- a\n\n### More\n\n- b\n\n## Facts\n\n- c\n", [11]),
        (f"{FENCE}yaml\n- a\n{FENCE}\n- b\n", [4]),
        (f"~~~~\n{FENCE}\n- a\n~~~\n- a\n~~~~\n", []),
        ("1. a step\n* a star\n", []),
        ("- a [sb-101]\n", [1]),
    ],
)
def test_a_statement_without_a_cite_is_named_with_its_line(
    write: Write, capsys: pytest.CaptureFixture[str], text: str, lines: list[int]
) -> None:
    root = _plugin(write, _toml(SOURCE), f"{text}\nEnd. [SB-101]\n")
    _, out = _run(root, capsys)
    assert [row.split(": ")[0] for row in out[:-1]] == [f"SC-01 references/a.md:{n}" for n in lines]


def test_an_unknown_id_is_named(write: Write, capsys: pytest.CaptureFixture[str]) -> None:
    root = _plugin(write, _toml(SOURCE), "- a [SB-101, SB-999]\n")
    assert _run(root, capsys) == (
        1,
        [
            "SC-02 references/a.md:1: SB-999 is not in sources.toml",
            "sources: 1 finding in 1 source and 1 reference",
        ],
    )


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("url", "http://example.com"),
        ("holds", "all"),
        ("holds", "the docs of 11"),
        ("read", "22-12-2026"),
        ("read", "2026-02-30"),
        ("status", "new"),
        ("how", "guess"),
    ],
)
def test_a_bad_key_is_a_finding(write: Write, capsys: pytest.CaptureFixture[str], key: str, value: str) -> None:
    code, out = _run(_plugin(write, _toml({**SOURCE, key: value}), "- a [SB-101]\n"), capsys)
    assert code == 1
    assert out[0].startswith(f"SC-03 SB-101: {key} must ")
    assert len(out) == 2


@pytest.mark.parametrize("key", sorted(set(SOURCE) - {"id"}))
def test_a_missing_key_is_a_finding(write: Write, capsys: pytest.CaptureFixture[str], key: str) -> None:
    entry = {name: value for name, value in SOURCE.items() if name != key}
    _, out = _run(_plugin(write, _toml(entry), "- a [SB-101]\n"), capsys)
    assert out[0].startswith(f"SC-03 SB-101: {key} must ")


@pytest.mark.parametrize("holds", ["11.0+", "9.x or older", "Vitest 5.1.2", "@storybook/addon-mcp 11.0.8", "vite@8.0"])
def test_a_version_or_a_package_and_a_version_holds(
    write: Write, capsys: pytest.CaptureFixture[str], holds: str
) -> None:
    assert _run(_plugin(write, _toml({**SOURCE, "holds": holds}), "- a [SB-101]\n"), capsys)[0] == 0


def test_a_source_without_an_id_and_a_bad_record_are_findings(write: Write, capsys: pytest.CaptureFixture[str]) -> None:
    entry = {name: value for name, value in SOURCE.items() if name != "id"}
    _, out = _run(_plugin(write, _toml(entry, record=""), "text\n"), capsys)
    assert [row.split(": ")[0] for row in out[:-1]] == ["SC-03 record"] * 3 + ["SC-03 source 1"]


def test_an_unused_source_and_a_double_id_are_findings(write: Write, capsys: pytest.CaptureFixture[str]) -> None:
    root = _plugin(write, _toml(SOURCE, SOURCE, {**SOURCE, "id": "SB-102"}), "- a [SB-101]\n")
    _, out = _run(root, capsys)
    assert out == [
        "SC-04 SB-102: no reference cites this source",
        "SC-05 SB-101: 2 sources have this id",
        "sources: 2 findings in 3 sources and 1 reference",
    ]


@pytest.mark.parametrize(
    ("args", "code"),
    [
        ([], 0),
        (["--today", "2027-06-20"], 0),
        (["--today", "2027-06-21"], 1),
        (["--today", "2027-01-22", "--max-age", "30"], 1),
    ],
)
def test_the_age_check_needs_a_day(
    write: Write, capsys: pytest.CaptureFixture[str], args: list[str], code: int
) -> None:
    found, out = _run(_plugin(write, _toml(SOURCE), "- a [SB-101]\n"), capsys, *args)
    assert found == code
    assert [row for row in out if row.startswith("SC-06 SB-101: ")] == out[:-1]


@pytest.mark.parametrize("toml", ["[record", "source = 3\n"])
def test_a_broken_file_exits_two(write: Write, capsys: pytest.CaptureFixture[str], toml: str) -> None:
    assert _run(_plugin(write, toml, "text\n"), capsys)[0] == 2


def test_a_missing_file_and_a_bad_day_exit_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert sources.main(["--root", str(tmp_path)]) == 2
    assert capsys.readouterr().err == "sources: cannot read sources.toml\n"
    with pytest.raises(SystemExit) as stop:
        sources.main(["--root", str(tmp_path), "--today", "soon"])
    assert stop.value.code == 2


def test_a_claim_keeps_the_text_of_its_later_lines() -> None:
    found = claims("- one\n  two [SB-1]\n- three\n")
    assert [(claim.line, claim.cites) for claim in found] == [(1, ("SB-1",)), (3, ())]


def test_the_module_runs_as_a_command(write: Write) -> None:
    root = _plugin(write, _toml(SOURCE), "- a [SB-101]\n")
    done = subprocess.run(
        [sys.executable, "-m", "devkit_storybook.sources", "--root", str(root)],
        env={**os.environ, "PYTHONPATH": str(Path(sources.__file__).parents[1])},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stdout) == (0, "sources: 0 findings in 1 source and 1 reference\n")
