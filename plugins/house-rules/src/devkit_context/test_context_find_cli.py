from __future__ import annotations

import json
from pathlib import Path

import pytest

from devkit_context.__main__ import main
from devkit_context.commands import PathError, root_path

GOOD = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "context" / "good"
ROOT = ["--root", str(GOOD)]


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = main([*argv, *ROOT])
    return code, capsys.readouterr().out


@pytest.mark.req("CT-02")
def test_find_cli_prints_one_line_for_each_row(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, "find", "--kind", "adr", "--tag", "alpha")
    assert code == 0
    assert out.splitlines() == [
        'docs/adr/0001-one-store.md adr [adr, docs, alpha] 13 "Keep the orders in one store."',
        "find: 1 rows",
    ]


@pytest.mark.req("CT-03")
def test_find_cli_cuts_at_the_limit_and_counts_the_rest(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, "find", "--limit", "2")
    assert code == 0
    assert out.splitlines()[-1] == "find: 2 rows, 8 more rows cut by --limit"


@pytest.mark.req("CT-05")
def test_no_command_prints_body_text(capsys: pytest.CaptureFixture[str]) -> None:
    outs = [
        run(capsys, "find", "--text", "zebraword", "--body")[1],
        run(capsys, "find", "--text", "zebraword", "--body", "--json")[1],
        run(capsys, "for", "src/alpha/one.py", "--records")[1],
        run(capsys, "for", "src/alpha/one.py", "--json")[1],
        run(capsys, "validate", "src/alpha/AGENTS.md", "AGENTS.md")[1],
        run(capsys, "check")[1],
    ]
    assert "body=1" in outs[0]
    assert all("ZEBRAWORD" not in out for out in outs)


@pytest.mark.req("CT-10")
def test_json_has_a_schema_number(capsys: pytest.CaptureFixture[str]) -> None:
    for argv in (["find", "--json"], ["for", "src/alpha/one.py", "--json"], ["check", "--json"]):
        payload = json.loads(run(capsys, *argv)[1])
        assert payload["schema"] == 1 and payload["command"] == argv[0]


@pytest.mark.req("CT-10")
def test_find_and_for_give_the_same_bytes_two_times(capsys: pytest.CaptureFixture[str]) -> None:
    for argv in (["find", "--text", "order"], ["for", "src/alpha/one.py", "--req", "AL-01"]):
        assert run(capsys, *argv) == run(capsys, *argv)


@pytest.mark.req("CT-11")
@pytest.mark.parametrize("argv", [["find", "--limit", "-1"], ["for", "../x.py"], ["for", "a.py", "--budget", "-1"]])
def test_bad_input_exits_2(capsys: pytest.CaptureFixture[str], argv: list[str]) -> None:
    assert run(capsys, *argv)[0] == 2


@pytest.mark.req("CT-12")
def test_find_for_and_validate_write_no_file(capsys: pytest.CaptureFixture[str]) -> None:
    before = sorted((p.as_posix(), p.stat().st_mtime_ns) for p in GOOD.rglob("*"))
    run(capsys, "find", "--body", "--text", "x")
    run(capsys, "for", "src/alpha/one.py")
    run(capsys, "validate", "AGENTS.md")
    run(capsys, "check")
    assert sorted((p.as_posix(), p.stat().st_mtime_ns) for p in GOOD.rglob("*")) == before


@pytest.mark.req("CS-08")
def test_for_cli_lists_the_rows_that_the_budget_moves(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, "for", "src/alpha/one.py", "--budget", "100")
    lines = out.splitlines()
    assert code == 0
    assert "not_loaded docs/design/alpha.md 13 budget" in lines
    assert lines[-1] == "for: 5 rows, 90 lines, 2 not loaded"


@pytest.mark.req("CT-11")
def test_root_path_keeps_a_path_in_the_root() -> None:
    assert root_path(GOOD, "src/./alpha/one.py", must_exist=True) == "src/alpha/one.py"
    assert root_path(GOOD, str(GOOD / "AGENTS.md"), must_exist=True) == "AGENTS.md"
    assert root_path(GOOD, "src/new.py", must_exist=False) == "src/new.py"
    with pytest.raises(PathError):
        root_path(GOOD, "src/new.py", must_exist=True)
