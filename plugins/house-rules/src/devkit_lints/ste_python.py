"""Comment and docstring entries of Python source for ``ste_source``. Standard library only.

An entry is one line of prose. An item entry starts a new list item, so it does not join the line before it.
Items are JSDoc tag lines, column-aligned lines and the lines of an ``Args:`` or ``Returns:`` section.
"""

from __future__ import annotations

import ast
import io
import keyword
import re
import tokenize
from dataclasses import dataclass

SECTION_HEADER = re.compile(
    r"^(Args|Arguments|Parameters|Returns|Raises|Yields|Examples?|Attributes|Notes?|Usage|See Also)\s*:\s*$"
)
SECTION_ITEM = re.compile(r"^\*{0,2}\w+(\s*\([^)]*\))?\s*:\s")
FIELD_PREFIX = re.compile(r"^:\w+(\s+[^\s:]+)?:\s*")
COLUMNS = re.compile(r"^\S+\s{2,}\S")
BLOCK_HEADER = re.compile(r"^(if|elif|else|for|while|try|except|finally|with|def|class)\b.*:$")
CODE_CHARS = frozenset("=(){}[]")


@dataclass(frozen=True)
class Entry:
    line: int
    text: str
    trailing: bool
    item: bool = False


def is_item(text: str) -> bool:
    """True for a JSDoc tag line or a column-aligned line."""
    return text.startswith("@") or bool(COLUMNS.match(text))


def is_python_code(text: str) -> bool:
    first = text.split(maxsplit=1)[0] if text.split() else ""
    if BLOCK_HEADER.match(text) and keyword.iskeyword(first):
        return True
    try:
        ast.parse(text)
    except SyntaxError:
        return False
    return bool(CODE_CHARS & set(text)) or keyword.iskeyword(first)


def clean(text: str, marker_char: str) -> str:
    return text.strip().lstrip(marker_char + "!*").strip()


def _comments(source: str) -> list[Entry]:
    lines = source.splitlines()
    out: list[Entry] = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type != tokenize.COMMENT:
            continue
        number = tok.start[0]
        if number == 1 and tok.string.startswith("#!"):
            continue
        trailing = bool(lines[number - 1][: tok.start[1]].strip())
        text = clean(tok.string, "#")
        out.append(Entry(number, text, trailing, is_item(text)))
    return out


def _docstring_entries(first_line: int, value: str) -> list[Entry]:
    out: list[Entry] = []
    in_example = in_section = after_header = False
    for offset, raw in enumerate(value.splitlines()):
        text = raw.strip()
        if not text:
            in_example = in_section = False
            continue
        if text.startswith((">>>", "...")):
            in_example = True
        if SECTION_HEADER.match(text):
            in_section = after_header = True
            continue
        if in_example:
            continue
        item = is_item(text) or (in_section and (after_header or bool(SECTION_ITEM.match(text))))
        after_header = False
        out.append(Entry(first_line + offset, FIELD_PREFIX.sub("", text), False, item))
    return out


def _docstrings(tree: ast.AST) -> list[Entry]:
    out: list[Entry] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        head = node.body[0] if node.body else None
        if isinstance(head, ast.Expr) and isinstance(head.value, ast.Constant) and isinstance(head.value.value, str):
            out.extend(_docstring_entries(head.value.lineno, head.value.value))
    return out


def python_entries(source: str) -> list[Entry]:
    """Comment and docstring entries of Python ``source``. Raise ``ValueError`` when it does not parse."""
    try:
        tree = ast.parse(source)
        return _comments(source) + _docstrings(tree)
    except (SyntaxError, tokenize.TokenError) as err:
        raise ValueError(f"cannot parse Python: {err}") from err
