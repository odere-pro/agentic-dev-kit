"""Compare two versions of a source file without comments and docstrings (`ste_check --same-code OLD NEW`).

The Fix mode of the ``ste`` skill edits comment text only. This check proves it: the code tokens must be equal.
Python compares the token stream without comments, blank lines and docstrings. Other languages compare the
non-blank code lines without the comment text.
"""

from __future__ import annotations

import ast
import io
import tokenize

from devkit_lints.ste_source import BLOCK_OPEN, FAMILIES, next_marker, normalise_suffix

SKIPPED_TOKENS = frozenset({tokenize.COMMENT, tokenize.NL, tokenize.ENCODING})
DOCSTRING_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def _docstring_starts(tree: ast.AST) -> set[tuple[int, int]]:
    starts = set()
    for node in ast.walk(tree):
        if not isinstance(node, DOCSTRING_OWNERS) or not node.body:
            continue
        head = node.body[0]
        if isinstance(head, ast.Expr) and isinstance(head.value, ast.Constant) and isinstance(head.value.value, str):
            starts.add((head.value.lineno, head.value.col_offset))
    return starts


def _python_tokens(text: str) -> list[tuple[int, str]]:
    try:
        docstrings = _docstring_starts(ast.parse(text))
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (SyntaxError, tokenize.TokenError) as err:
        raise ValueError(f"cannot parse Python: {err}") from err
    return [
        (tok.type, tok.string)
        for tok in tokens
        if tok.type not in SKIPPED_TOKENS and not (tok.type == tokenize.STRING and tok.start in docstrings)
    ]


def _strip_line(line: str, markers: tuple[str, ...], in_block: bool) -> tuple[str, bool]:
    code: list[str] = []
    pos = 0
    while pos < len(line):
        if in_block:
            end = line.find("*/", pos)
            if end < 0:
                return "".join(code), True
            in_block, pos = False, end + 2
            continue
        start, marker = next_marker(line, pos, markers)
        if start < 0:
            code.append(line[pos:])
            break
        code.append(line[pos:start])
        if marker != BLOCK_OPEN:
            break
        in_block, pos = True, start + 2
    return "".join(code), in_block


def _other_lines(text: str, markers: tuple[str, ...]) -> list[str]:
    lines: list[str] = []
    in_block = False
    for raw in text.splitlines():
        code, in_block = _strip_line(raw, markers, in_block)
        if code.strip():
            lines.append(code.rstrip())
    return lines


def code_tokens(text: str, suffix: str) -> list[tuple[int, str]] | list[str]:
    """The code of ``text`` without comments and docstrings, in a form that compares with ``==``."""
    name = normalise_suffix(suffix)
    return _python_tokens(text) if name == "py" else _other_lines(text, FAMILIES[name])


def same_code(old: str, new: str, suffix: str) -> bool:
    """True when ``old`` and ``new`` differ only in comments, docstrings and blank lines."""
    return code_tokens(old, suffix) == code_tokens(new, suffix)
