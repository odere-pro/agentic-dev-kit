from __future__ import annotations

import pytest

from devkit_context.block import BlockRules, block_problems, description_of, parse_tags, split_block

RULES = BlockRules(kinds=frozenset({"adr", "readme"}), scopes=frozenset({"docs"}), features=frozenset({"alpha"}))
GOOD = '---\ndescription: "One store."\ntags: [adr, docs]\ntimestamp: 2026-12-08T15:23:51Z\n---\n\n# ADR\n'


def codes(text: str, rules: BlockRules = RULES) -> list[str]:
    split = split_block(text)
    assert split is not None
    return [f.code for f in block_problems(*split, rules)]


@pytest.mark.req("FM-01")
def test_frontmatter_good_block_has_no_findings() -> None:
    assert codes(GOOD) == []
    assert split_block(GOOD) == (
        ['description: "One store."', "tags: [adr, docs]", "timestamp: 2026-12-08T15:23:51Z"],
        "\n# ADR\n",
    )


@pytest.mark.req("FM-01")
def test_frontmatter_no_fence_on_line_one_or_no_end_gives_no_block() -> None:
    assert split_block("# ADR\n") is None
    assert split_block(" ---\ndescription: x\n---\n") is None
    assert split_block("---\ndescription: x\n") is None


@pytest.mark.req("FM-01")
def test_frontmatter_wrong_keys_or_spacing_are_fb02() -> None:
    assert codes(GOOD.replace("---\n\n# ADR", "---\n# ADR")) == ["FB-02"]
    assert codes(GOOD.replace("---\n\n# ADR", "---\n\n\n# ADR")) == ["FB-02"]
    assert codes(GOOD.replace("---\n\n# ADR\n", "---\n")) == ["FB-02"]
    assert codes(GOOD.replace("timestamp", "owner: me\ntimestamp")) == ["FB-02"]
    swapped = GOOD.replace(
        'description: "One store."\ntags: [adr, docs]', 'tags: [adr, docs]\ndescription: "One store."'
    )
    assert codes(swapped) == ["FB-02"]


@pytest.mark.req("FM-02")
@pytest.mark.parametrize(
    "value",
    ["One store.", '"One "big" store."', '"One \\\\ store."', '"One store"', '""', '"' + "a" * 200 + '."'],
)
def test_frontmatter_bad_description_is_fb03(value: str) -> None:
    assert "FB-03" in codes(GOOD.replace('"One store."', value))


@pytest.mark.req("FM-02")
def test_frontmatter_description_runs_the_style_check() -> None:
    rules = BlockRules(
        kinds=frozenset({"adr"}), scopes=frozenset({"docs"}), style=lambda text: ["ST-05"] if "should" in text else []
    )
    assert codes(GOOD, rules) == []
    split = split_block(GOOD.replace("One store.", "You should keep one store."))
    assert split is not None
    assert [f.message for f in block_problems(*split, rules)] == ["the description fails ST-05"]
    assert description_of(split[0]) == "You should keep one store."


@pytest.mark.req("FM-03")
@pytest.mark.parametrize(
    "tags",
    [
        "[adr,docs]",
        "adr, docs",
        "[]",
        "[adr, ]",
        "[memo, docs]",
        "[adr, docs, docs]",
        "[adr, beta]",
        "[adr, docs, alpha, a, b, c]",
    ],
)
def test_frontmatter_bad_tags_are_fb04(tags: str) -> None:
    assert "FB-04" in codes(GOOD.replace("[adr, docs]", tags))


@pytest.mark.req("FM-03")
def test_frontmatter_a_feature_name_is_a_legal_scope_tag() -> None:
    assert codes(GOOD.replace("[adr, docs]", "[adr, alpha]")) == []
    assert parse_tags("[adr, alpha]") == ["adr", "alpha"]
    assert parse_tags("[adr,alpha]") is None


@pytest.mark.req("FM-04")
def test_frontmatter_a_file_in_a_feature_needs_the_feature_tag() -> None:
    rules = BlockRules(
        kinds=RULES.kinds, scopes=RULES.scopes, features=RULES.features, path="src/alpha/x.md", feature="alpha"
    )
    assert codes(GOOD, rules) == ["FB-05"]
    assert codes(GOOD.replace("[adr, docs]", "[adr, alpha]"), rules) == []


@pytest.mark.req("FM-05")
@pytest.mark.parametrize(
    "value",
    ["2026-12-08", "2026-12-08T15:23:51+01:00", "2026-12-08 15:23:51Z", "2026-02-30T10:00:00Z", "2026-12-08T25:00:00Z"],
)
def test_frontmatter_bad_timestamp_is_fb06(value: str) -> None:
    assert codes(GOOD.replace("2026-12-08T15:23:51Z", value)) == ["FB-06"]
