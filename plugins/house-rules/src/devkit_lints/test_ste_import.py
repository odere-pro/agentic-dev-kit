from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints import ste_import

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "ste" / "wrapped.md"
OFF = "<!-- lint-style: off imported standard with counter-examples -->"
EXPECTED = f"""{OFF}

# Title

| a | b |
|---|---|
| 1 | 2 |

Use `code` here (`SD-1`).

- one
- two

Para one.

Para two.

```bash
npm run x
npm run y
```

> [!NOTE]
> A note.

`x` is code.

Keep `a` and `b` as they are.
"""


def _import(tmp_path: Path) -> str:
    dest = tmp_path / "out.md"
    assert ste_import.main([str(FIXTURE), str(dest)]) == 0
    return dest.read_text(encoding="utf-8")


@pytest.mark.req("HR-01")
def test_import_unwraps_lines_and_places_blank_lines(tmp_path: Path) -> None:
    assert _import(tmp_path) == EXPECTED


@pytest.mark.req("HR-01")
def test_import_strips_one_or_two_backticks_and_pad_space() -> None:
    assert ste_import.unwrap("`plain`") == "plain"
    assert ste_import.unwrap("``a `b` c``") == "a `b` c"
    assert ste_import.unwrap("` ```` `") == "````"
    assert ste_import.unwrap("`` `x` ``") == "`x`"


@pytest.mark.req("HR-01")
def test_import_keeps_a_line_that_only_starts_and_ends_with_code() -> None:
    assert ste_import.unwrap("`a` and `b`") == "`a` and `b`"
    assert ste_import.unwrap("no wrapper") == "no wrapper"


@pytest.mark.req("HR-01")
def test_import_twice_gives_the_same_text(tmp_path: Path) -> None:
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    ste_import.main([str(FIXTURE), str(first)])
    ste_import.main([str(first), str(second)])
    assert second.read_text(encoding="utf-8") == first.read_text(encoding="utf-8")


@pytest.mark.req("HR-01")
def test_import_keeps_a_four_backtick_fence_around_a_three_backtick_line(tmp_path: Path) -> None:
    src = tmp_path / "src.md"
    src.write_text("` ````markdown `\n\n` ```bash `\n\n`run`\n\n` ``` `\n\n` ```` `\n\n`After.`\n", encoding="utf-8")
    dest = tmp_path / "dest.md"
    ste_import.main([str(src), str(dest)])
    body = dest.read_text(encoding="utf-8").split("\n\n", 1)[1]
    assert body == "````markdown\n```bash\nrun\n```\n````\n\nAfter.\n"


@pytest.mark.req("HR-02")
def test_check_exits_1_when_a_wrapped_line_remains(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "a.md").write_text("`wrapped line`\n", encoding="utf-8")
    assert ste_import.main(["--check", str(tmp_path)]) == 1
    assert "a.md:1" in capsys.readouterr().out


@pytest.mark.req("HR-02")
def test_check_exits_0_for_an_imported_folder(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text(_import(tmp_path), encoding="utf-8")
    assert ste_import.main(["--check", str(tmp_path)]) == 0


@pytest.mark.req("HR-02")
def test_check_ignores_wrapped_looking_lines_inside_fences(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("```text\n`inside`\n```\n", encoding="utf-8")
    assert ste_import.main(["--check", str(tmp_path)]) == 0


@pytest.mark.req("HR-02")
def test_bad_arguments_exit_2(tmp_path: Path) -> None:
    assert ste_import.main([]) == 2
    assert ste_import.main([str(tmp_path / "missing.md"), str(tmp_path / "out.md")]) == 2
    assert ste_import.main(["--check", str(tmp_path / "missing")]) == 2
