from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import lint_style

pytestmark = pytest.mark.req("HR-07")
MODAL = "The client should retry."
CONTRACTION = "The server doesn't retry."
LATIN = "Use a safe format, e.g. JSON."
ABBREVIATION = "The SME approves the draft."
DO_NOT_USE = "Edit the config."


def _rules(text: str, level: int = 0, vocab: tuple[int, ...] = ()) -> list[str]:
    return [p.rule for p in lint_style.check_text(text, "x.md", level=level, vocab=vocab)]


def test_level_zero_is_the_default_and_adds_nothing() -> None:
    for text in (MODAL, CONTRACTION, LATIN, ABBREVIATION, DO_NOT_USE):
        assert _rules(text) == []
        assert lint_style.check_text(text, "x.md") == []


def test_level_one_adds_modal_contraction_latin_and_abbreviation() -> None:
    assert _rules(MODAL, 1) == ["ST-05"]
    assert _rules(CONTRACTION, 1) == ["ST-06"]
    assert _rules(LATIN, 1) == ["ST-07"]
    assert _rules(ABBREVIATION, 1) == ["ST-08"]


def test_level_one_leaves_do_not_use_and_sentence_length_to_other_levels() -> None:
    assert _rules(DO_NOT_USE, 1, (1,)) == []
    long_sentence = " ".join(["word"] * 30) + "."
    assert _rules(long_sentence, 1) == ["ST-01"]


def test_level_two_adds_do_not_use_words_of_the_selected_vocabularies() -> None:
    assert _rules(DO_NOT_USE, 2, (1,)) == ["ST-09"]
    assert _rules(DO_NOT_USE, 2) == []
    assert _rules(DO_NOT_USE, 2, (2,)) == []


def test_opt_out_line_silences_every_level() -> None:
    assert _rules(f"<!-- lint-style: off quoted standard -->\n{MODAL}", 2, (1,)) == []


def test_problem_text_names_the_file_and_line() -> None:
    problem = lint_style.check_text(f"Intro.\n\n{MODAL}", "doc.md", level=1)[0]

    assert str(problem).startswith("doc.md:3: ST-05 ")


def _write(root: Path, config: str, text: str = MODAL) -> Path:
    (root / "devkit.toml").write_text(f"[project]\napps = []\n\n[lints]\n{config}\n", encoding="utf-8")
    (root / "doc.md").write_text(text + "\n", encoding="utf-8")
    return root


def test_lint_reads_ste_level_from_devkit_toml(tmp_path: Path) -> None:
    assert lint_style.lint(_write(tmp_path, "ste_level = 0")) == []
    assert [p.rule for p in lint_style.lint(_write(tmp_path, "ste_level = 1"))] == ["ST-05"]


def test_lint_reads_ste_vocab_for_level_two(tmp_path: Path) -> None:
    root = _write(tmp_path, "ste_level = 2\nste_vocab = [1]", DO_NOT_USE)

    assert [p.rule for p in lint_style.lint(root)] == ["ST-09"]


def test_a_missing_ste_level_means_level_zero(tmp_path: Path) -> None:
    assert lint_style.lint(_write(tmp_path, "skip = []")) == []


@pytest.mark.parametrize(
    "config", ["ste_level = 3", "ste_level = 'one'", "ste_level = 2\nste_vocab = [1, 2, 3, 4]", "ste_level = 2"]
)
def test_bad_config_exits_two(tmp_path: Path, config: str, capsys: pytest.CaptureFixture[str]) -> None:
    root = _write(tmp_path, config)

    assert lint_style.main(["--root", str(root)]) == 2
    assert "ste_" in capsys.readouterr().err


def test_lint_skips_abbreviations_of_ste_glossary(tmp_path: Path) -> None:
    root = _write(tmp_path, 'ste_level = 1\nste_glossary = ["SME"]', ABBREVIATION)

    assert lint_style.lint(root) == []


def test_lint_rejects_a_bad_ste_glossary(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ste_glossary"):
        lint_style.lint(_write(tmp_path, "ste_level = 1\nste_glossary = 3"))


def test_lint_skips_kept_words_at_level_two(tmp_path: Path) -> None:
    root = _write(tmp_path, 'ste_level = 2\nste_vocab = [1]\nste_keep = ["config"]', DO_NOT_USE)

    assert lint_style.lint(root) == []


def test_lint_rejects_a_bad_ste_keep(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ste_keep"):
        lint_style.lint(_write(tmp_path, "ste_level = 2\nste_vocab = [1]\nste_keep = 3"))


@pytest.mark.req("HR-40")
def test_level_two_without_a_vocabulary_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ste_level 2 needs ste_vocab"):
        lint_style.lint(_write(tmp_path, "ste_level = 2"))
