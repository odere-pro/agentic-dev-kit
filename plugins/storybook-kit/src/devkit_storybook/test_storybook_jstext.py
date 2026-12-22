from __future__ import annotations

import pytest

from devkit_storybook.jstext import elements, fields, quoted, source, value_end

pytestmark = pytest.mark.req("SK-01")


@pytest.mark.parametrize(
    ("text", "gone", "kept"),
    [
        ("a // sleep(1)\nb", "sleep", "b"),
        ("a /* sleep(1)\n */ b", "sleep", "b"),
        ("<!-- sleep(1) --> b", "sleep", "b"),
        ("const u = 'https://a.b'; c", "nothing-here", "https://a.b"),
        ("<p>https://a.b/c</p>", "nothing-here", "a.b/c"),
        ("stories: ['../src/**/*.stories.tsx'], b", "nothing-here", "*.stories.tsx"),
        ("accept */* and more", "nothing-here", "more"),
        ("don't stop // sleep(1)", "sleep", "stop"),
    ],
)
def test_comments_go_and_strings_stay(text: str, gone: str, kept: str) -> None:
    code = source("a.ts", text).code
    assert gone not in code
    assert kept in code
    assert len(code) == len(text)


def test_the_mask_hides_brackets_and_words_in_strings() -> None:
    src = source("a.ts", "x({ a: '})', b: `Math.random()` })")
    assert "random" not in src.mask
    assert src.mask.count("}") == 1


def test_a_line_number_survives_a_comment_block() -> None:
    src = source("a.ts", "/*\n\n*/\nfoo")
    assert src.line(src.code.index("foo")) == 4


def test_fields_read_the_top_level_only() -> None:
    src = source("a.ts", "{ a: 1, 'b': { c: 2 }, async play({ d }) {}, e }")
    assert list(fields(src, 0)) == ["a", "b", "play", "e"]


def test_elements_keep_nested_commas_together() -> None:
    src = source("a.ts", "['a', { name: 'b', options: { c: [1, 2] } }, f('d', 'e'),]")
    found = elements(src, 0)
    assert len(found) == 3
    assert quoted(src, found[2]) == ["d", "e"]


def test_an_open_bracket_without_an_end_stops_at_the_end_of_the_text() -> None:
    src = source("a.ts", "{ a: [1, 2")
    assert list(fields(src, 0)) == ["a"]
    assert value_end(src.mask, 4) == len(src.text)
