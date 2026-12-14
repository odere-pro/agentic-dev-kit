from __future__ import annotations

import time

import pytest

from devkit_config.yaml_dump import dump
from devkit_config.yaml_subset import MAX_GATHER_LINES, MAX_NODES, YamlError, load

pytestmark = pytest.mark.req("SO-02")

LINEAR_CPU_BUDGET_S = 1.0


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("- a\n-\n  b: 1\n", ["a", {"b": 1}]),
        ("-\n", [None]),
        ("- ", [None]),
        ("a: |+\n  x\n\n", {"a": "x\n\n"}),
        ("a: >\n x\n y\n\n z", {"a": "x y\nz"}),
        ("a: |\n\n  x", {"a": "\nx"}),
        ("a: |\n  x\n", {"a": "x\n"}),
        ("a: x\t# note\n", {"a": "x"}),
    ],
)
def test_edge_forms_read_as_safe_load_reads_them(text: str, want: object) -> None:
    assert load(text) == want


@pytest.mark.parametrize(
    "text",
    ["a: \ud800\n", "a: " + "9" * 5000 + "\n", "a: 1." + "9" * 5000 + "\n"],
)
def test_odd_input_gives_a_yaml_error_and_no_other_error(text: str) -> None:
    with pytest.raises(YamlError):
        load(text)


@pytest.mark.parametrize(
    "text",
    ["a: [\n" + "1,\n" * 20_000, 'a: "\n' + "x\n" * 20_000, "a: [\n" + '"]",\n' * 20_000],
)
def test_an_unclosed_value_fails_fast(text: str) -> None:
    start = time.process_time()
    with pytest.raises(YamlError, match=f"more than {MAX_GATHER_LINES} lines"):
        load(text)
    assert time.process_time() - start < LINEAR_CPU_BUDGET_S


def test_flow_items_count_against_the_node_limit() -> None:
    with pytest.raises(YamlError, match=f"more than {MAX_NODES} values"):
        load("a: [" + "1," * MAX_NODES + "1]")


def test_a_closed_multi_line_flow_value_still_reads() -> None:
    assert load("a: [\n  1,\n  2,\n  3\n]\nb: 'x\n  y'\n") == {"a": [1, 2, 3], "b": "x y"}


@pytest.mark.parametrize("char", ["\x85", "\N{LINE SEPARATOR}", "\N{PARAGRAPH SEPARATOR}"])
def test_dump_quotes_yaml_line_breaks(char: str) -> None:
    text = dump({"a": f"x{char}y"})
    assert '"' in text
    assert load(text) == {"a": f"x{char}y"}


def test_ambiguous_plain_values_come_back_as_text_only_when_asked() -> None:
    text = "timestamp: 2026-12-12T10:00:00Z\ntags: [a, 07]\nport: 0x1F\n"
    with pytest.raises(YamlError, match="put it in quotes"):
        load(text)
    assert load(text, ambiguous="text") == {"timestamp": "2026-12-12T10:00:00Z", "tags": ["a", "07"], "port": "0x1F"}
    with pytest.raises(ValueError, match="ambiguous must be"):
        load(text, ambiguous="date")
