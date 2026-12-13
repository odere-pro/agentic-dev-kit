from __future__ import annotations

import pytest

from devkit_config.strict import Fields, SchemaError, require_map, where

pytestmark = pytest.mark.req("SO-03")


def _error(fn: object) -> str:
    with pytest.raises(SchemaError) as info:
        fn()  # type: ignore[operator]
    return str(info.value)


def test_unknown_key_is_refused_with_its_path() -> None:
    assert _error(lambda: Fields({"a": 1, "zz": 2}, ("cases", 0), allowed={"a"})) == (
        "cases.0.zz: Extra inputs are not permitted"
    )


def test_unknown_keys_pass_when_the_schema_is_open() -> None:
    assert Fields({"a": 1, "zz": 2}).integer("a") == 1


def test_missing_required_key_and_defaults() -> None:
    f = Fields({"a": "x"})
    assert _error(lambda: f.text("b")) == "b: Field required"
    assert f.text("b", "d") == "d"
    assert f.text("b", None) is None
    assert f.integer("n", None) is None


def test_types_are_strict() -> None:
    f = Fields({"s": 1, "i": True, "b": "yes", "m": [], "n": "1", "t": [1]})
    assert _error(lambda: f.text("s")) == "s: Input should be a valid string"
    assert _error(lambda: f.integer("i")) == "i: Input should be a valid integer"
    assert _error(lambda: f.flag("b")) == "b: Input should be a valid boolean"
    assert _error(lambda: f.mapping("m")) == "m: Input should be a valid dictionary"
    assert _error(lambda: f.number("n")) == "n: Input should be a valid number"
    assert _error(lambda: f.texts("t")) == "t: Input should be a valid list of strings"


def test_constraints() -> None:
    f = Fields({"s": "", "e": "see it", "c": 1, "lo": -1, "hi": 900, "l": []})
    assert _error(lambda: f.text("s", min_len=1)) == "s: String should have at least 1 character"
    assert "should match pattern" in _error(lambda: f.text("e", pattern=r"^\S+:\d+$"))
    assert _error(lambda: f.choice("c", (True, "unknown"))) == "c: Input should be True or 'unknown'"
    assert _error(lambda: f.integer("lo", lo=0)) == "lo: Input should be greater than or equal to 0"
    assert _error(lambda: f.integer("hi", hi=600)) == "hi: Input should be less than or equal to 600"
    assert _error(lambda: f.texts("l", min_len=1)) == "l: List should have at least 1 item"


def test_good_values_come_back_typed() -> None:
    f = Fields({"n": 2, "t": ["a"], "c": "dev", "b": False, "m": {"k": 1}, "x": None})
    assert f.number("n") == 2.0 and isinstance(f.number("n"), float)
    assert f.texts("t", min_len=1) == ("a",)
    assert f.texts("x", None) is None
    assert f.choice("c", ("dev", "test")) == "dev"
    assert f.flag("b") is False
    assert f.mapping("m") == {"k": 1}
    assert f.at("k") == ("k",)


def test_the_root_must_be_a_mapping_with_text_keys() -> None:
    assert _error(lambda: require_map([1])) == "-: Input should be a valid dictionary"
    assert _error(lambda: require_map({1: "a"}, ("x",))) == "x: Input should be a valid dictionary"
    assert where(()) == "-"
