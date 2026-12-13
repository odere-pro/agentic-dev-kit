from __future__ import annotations

import pytest

from devkit_config.yaml_block import chomp, fold

pytestmark = pytest.mark.req("SO-01")


def test_fold_joins_lines_and_keeps_more_indented_lines_and_blank_runs() -> None:
    assert fold(["a", "b", "", "c"]) == "a b\nc"
    assert fold(["a", "  code", "b"]) == "a\n  code\nb"
    assert fold(["", "a"]) == "\na"


@pytest.mark.parametrize(("mode", "want"), [("clip", "x\n"), ("strip", "x"), ("keep", "x\n\n\n")])
def test_chomp_applies_the_three_modes(mode: str, want: str) -> None:
    assert chomp(["x", "", ""], mode, folded=False) == want


def test_an_empty_block_keeps_only_its_blank_lines_in_keep_mode() -> None:
    assert chomp(["", ""], "keep", folded=True) == "\n\n"
    assert chomp(["", ""], "clip", folded=True) == ""
