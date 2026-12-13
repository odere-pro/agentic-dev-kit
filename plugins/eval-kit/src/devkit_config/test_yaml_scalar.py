from __future__ import annotations

import pytest

from devkit_config.yaml_scalar import Flow, YamlError, double_quoted, resolve, single_quoted

pytestmark = pytest.mark.req("SO-01")


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("", None),
        ("~", None),
        ("On", True),
        ("NO", False),
        ("+12", 12),
        ("-0", 0),
        ("1.", 1.0),
        ("-.5", "-.5"),
        ("1e3", "1e3"),
        ("-.INF", float("-inf")),
        ("v1.2", "v1.2"),
        ("y", "y"),
    ],
)
def test_resolve_follows_the_safe_load_types(text: str, want: object) -> None:
    assert resolve(text) == want and type(resolve(text)) is type(want)


@pytest.mark.parametrize("text", ["0x1F", "0o17", "07", "1:30", "2026-01-02", "2026-01-02T10:00:00", "<<", "="])
def test_resolve_refuses_plain_values_that_safe_load_reads_in_another_way(text: str) -> None:
    with pytest.raises(YamlError, match="put it in quotes"):
        resolve(text)


def test_quoted_values_handle_escapes_folds_and_doubled_quotes() -> None:
    assert double_quoted('"a\\x41\\U0001F600\\_b"', 0) == ("aA\U0001f600\xa0b", 20)
    assert double_quoted('"one \\\n   two"', 0)[0] == "one two"
    assert double_quoted('"a\n\n  b"', 0)[0] == "a\nb"
    assert single_quoted("'it''s'", 0) == ("it's", 7)


def test_flow_values_nest_and_report_their_errors() -> None:
    assert Flow("{a: [1, {b: c}], d: , 'e': \"f\"}").parse() == {"a": [1, {"b": "c"}], "d": None, "e": "f"}
    assert Flow("[a b,\n c]").parse() == ["a b", "c"]
    for bad, words in [
        ("[1 2", "no closing"),
        ("[1] x", "after a flow value"),
        ("[1; 2", "no closing"),
        ("[&a]", "unsupported"),
    ]:
        with pytest.raises(YamlError, match=words):
            Flow(bad).parse()
    with pytest.raises(YamlError, match="expected ','"):
        Flow("{a: [1] b}").parse()
