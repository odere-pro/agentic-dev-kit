from __future__ import annotations

import datetime
import math
import random
from pathlib import Path

import pytest

from devkit_config.yaml_dump import dump
from devkit_config.yaml_subset import MAX_BYTES, YamlError, load

REPO = Path(__file__).resolve().parents[4]

LOADS = [
    ("a: 1\nb: two\n", {"a": 1, "b": "two"}),
    ("- a\n- b\n", ["a", "b"]),
    ("k:\n- x\n- y\n", {"k": ["x", "y"]}),
    ("k:\n  - x\n  - {a: 1, b: [2, 3]}\n", {"k": ["x", {"a": 1, "b": [2, 3]}]}),
    ("- name: a\n  tags: [x, y]\n- name: b\n", [{"name": "a", "tags": ["x", "y"]}, {"name": "b"}]),
    ("- - a\n  - b\n- c\n", [["a", "b"], "c"]),
    ("a: ~\nb: null\nc:\n", {"a": None, "b": None, "c": None}),
    ("a: true\nb: off\nc: Yes\n", {"a": True, "b": False, "c": True}),
    ("a: -3\nb: 1_000\nc: 0\n", {"a": -3, "b": 1000, "c": 0}),
    ("a: 1.5\nb: .5\nc: 1.0e+3\nd: 1e5\n", {"a": 1.5, "b": 0.5, "c": 1000.0, "d": "1e5"}),
    ("a: .inf\nb: -.inf\n", {"a": math.inf, "b": -math.inf}),
    ('a: "x\\ty \\"q\\" \\u00e9"\n', {"a": 'x\ty "q" é'}),
    ("a: 'it''s # not a comment'\n", {"a": "it's # not a comment"}),
    ("a: plain text # comment\n", {"a": "plain text"}),
    ("a: http://h:80/p#frag\n", {"a": "http://h:80/p#frag"}),
    ('"1": one\n2: two\n', {"1": "one", 2: "two"}),
    ("a: |\n  one\n  two\nb: x\n", {"a": "one\ntwo\n", "b": "x"}),
    ("a: |-\n  one\n\n", {"a": "one"}),
    ("a: |+\n  one\n\nb: 1\n", {"a": "one\n\n", "b": 1}),
    ("a: >-\n  one\n  two\n\n  three\n", {"a": "one two\nthree"}),
    ("a: >\n  one\n    deep\n  two\n", {"a": "one\n  deep\ntwo\n"}),
    ("a: long\n  plain\n\n  value\n", {"a": "long plain\nvalue"}),
    ("a: [x,\n  y]  # c\n", {"a": ["x", "y"]}),
    ('a: "two\n  lines"\n', {"a": "two lines"}),
    ("---\na: 1\n", {"a": 1}),
    ("# only a comment\n", None),
    ("", None),
    ("just text\n", "just text"),
    ("a: {}\nb: []\n", {"a": {}, "b": []}),
    ("a:\r\n  b: 1\r\n", {"a": {"b": 1}}),
]

REFUSALS = [
    ("a: &x 1\nb: *x\n", "anchors"),
    ("a: !!python/object x\n", "tags"),
    ("%YAML 1.1\n---\na: 1\n", "directives"),
    ("a: 1\n---\nb: 2\n", "one document"),
    ("a: 1\na: 2\n", "duplicate key"),
    ("a: 2026-12-12\n", "ambiguous"),
    ("a: 012\n", "ambiguous"),
    ("a: 1:20\n", "ambiguous"),
    ("<<: x\n", "ambiguous"),
    ("a: b: c\n", "mapping value"),
    ("a:\n\t- x\n", "tab"),
    ("a: [1, 2\n", "no closing"),
    ('a: "open\n', "no closing"),
    ("a: |2\n  x\n", "not supported"),
    ("? a\n: b\n", "complex keys"),
    ("a: 1\n  b: 2\n", "mapping value"),
    ("- a\nb: 1\n", "one document"),
    ("a: [b: c]\n", "single-pair"),
    ("a: {[1]: x}\n", "cannot be a key"),
    ("a: 'x' y\n", "unexpected text"),
    ("a: [,]\n", "empty entry"),
    ('a: "\\q"\n', "unknown escape"),
    ('a: "\\x4"\n', "bad .x escape"),
]


@pytest.mark.req("SO-01")
@pytest.mark.parametrize(("text", "want"), LOADS)
def test_load_reads_each_supported_form(text: str, want: object) -> None:
    assert load(text) == want


@pytest.mark.req("SO-01")
@pytest.mark.parametrize(("text", "words"), REFUSALS)
def test_load_refuses_unsupported_or_unsafe_input_with_the_line(text: str, words: str) -> None:
    with pytest.raises(YamlError, match=words) as info:
        load(text, source="f.yaml")
    assert str(info.value).startswith("f.yaml:")


@pytest.mark.req("SO-01")
def test_the_error_names_the_line_of_the_problem() -> None:
    with pytest.raises(YamlError, match=r"^f.yaml:3: "):
        load("a: 1\nb: 2\nc: &x 3\n", source="f.yaml")


@pytest.mark.req("SO-01")
def test_nan_is_read_as_nan() -> None:
    assert math.isnan(load("a: .nan\n")["a"])


@pytest.mark.req("SO-01")
def test_deep_nesting_and_large_input_are_refused() -> None:
    with pytest.raises(YamlError, match="deeper"):
        load("[" * 60 + "]" * 60)
    with pytest.raises(YamlError, match="deeper"):
        load("".join(f"{' ' * (2 * i)}k:\n" for i in range(60)))
    with pytest.raises(YamlError, match="larger"):
        load("a: " + "x" * (MAX_BYTES + 1))


def _repo_documents() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for path in sorted((REPO / "plugins").rglob("*")):
        if not path.is_file() or {"out", ".venv", "__pycache__"} & set(path.parts) or path.name.startswith("golden_"):
            continue
        text = path.read_text(encoding="utf-8") if path.suffix in {".yaml", ".yml", ".md"} else ""
        if path.suffix in {".yaml", ".yml"}:
            found.append((path.relative_to(REPO).as_posix(), text))
        elif text.startswith("---\n") and text.count("---") >= 2:
            found.append((path.relative_to(REPO).as_posix(), text.split("---", 2)[1]))
    return found


@pytest.mark.req("SO-01")
def test_load_equals_safe_load_on_every_yaml_text_of_the_repo() -> None:
    yaml = pytest.importorskip("yaml")
    docs = _repo_documents()
    assert len(docs) > 100
    for name, text in docs:
        want = yaml.safe_load(text)
        if _has_date(want):
            with pytest.raises(YamlError, match="put it in quotes"):
                load(text, source=name)
            assert load(text, source=name, ambiguous="text") == _dates_as_text(want, text), name
        else:
            assert load(text, source=name) == want, name


def _has_date(value: object) -> bool:
    if isinstance(value, dict):
        return any(_has_date(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_date(v) for v in value)
    return isinstance(value, datetime.date)


def _dates_as_text(value: object, text: str) -> object:
    if isinstance(value, dict):
        return {k: _dates_as_text(v, text) for k, v in value.items()}
    if isinstance(value, list):
        return [_dates_as_text(v, text) for v in value]
    if isinstance(value, datetime.date):
        return next(word for word in text.split() if word[:10] == value.isoformat()[:10])
    return value


def _random_value(rng: random.Random, depth: int) -> object:
    scalars: list[object] = [
        None,
        True,
        False,
        0,
        -7,
        2.5,
        "",
        "a b",
        "x: y",
        "#no",
        "1",
        "yes",
        "é\n\t",
        "- a",
        "q'\"",
    ]
    kind = rng.randrange(4 if depth < 4 else 1)
    if kind == 0:
        return rng.choice(scalars)
    if kind == 1:
        return [_random_value(rng, depth + 1) for _ in range(rng.randrange(4))]
    return {f"k{i}": _random_value(rng, depth + 1) for i in range(rng.randrange(4))}


@pytest.mark.req("SO-02")
def test_dump_then_load_gives_the_same_value() -> None:
    rng = random.Random(7)  # noqa: S311
    for _ in range(300):
        value = {"root": _random_value(rng, 0)}
        assert load(dump(value)) == value


@pytest.mark.req("SO-02")
def test_dump_writes_block_style_with_quotes_only_where_needed() -> None:
    data = {"requirements": [{"id": "AB-1", "approved": True, "note": "a: b"}], "empty": [], "n": 1.0e20}
    assert dump(data) == ('requirements:\n- id: AB-1\n  approved: true\n  note: "a: b"\nempty: []\nn: 1.0e+20\n')
    assert dump("x") == "x\n"
    assert dump([[1, 2], {"a": {"b": None}}]) == "- - 1\n  - 2\n- a:\n    b: null\n"


@pytest.mark.req("SO-02")
def test_dump_writes_special_floats_and_refuses_unknown_types() -> None:
    assert load(dump({"a": math.inf, "b": -math.inf})) == {"a": math.inf, "b": -math.inf}
    assert dump({"c": math.nan}) == "c: .nan\n"
    with pytest.raises(YamlError, match="cannot write"):
        dump({"a": object()})
