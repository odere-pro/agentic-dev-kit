"""Check comments and docstrings in source files against Simplified Technical English.

``check_source(path_or_text, suffix, profile="code-comment")`` builds a Markdown text with the same line count as the
source. Comment and docstring prose stays on its original line and every other line is blank. ``ste_check.scan`` then
reads that text, so the line numbers match the source. Tool directives, shebangs, licence lines, doctests and
commented-out code are skipped. A TODO or FIXME without an owner or ticket gives a ``todo-owner`` finding.
"""

from __future__ import annotations

import ast
import io
import keyword
import re
import tokenize
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

from devkit_lints.ste_check import Finding, scan

SLASH = "//"
BLOCK_OPEN = "/*"
HASH = "#"
DASH = "--"
SLASH_SUFFIXES = ("js", "ts", "tsx", "jsx", "java", "kt", "go", "rs", "c", "h", "cpp", "cs", "swift", "scala")
HASH_SUFFIXES = ("sh", "bash", "zsh", "rb", "yaml", "yml", "toml", "r", "pl")
DASH_SUFFIXES = ("sql", "lua", "hs")
FAMILIES: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(SLASH_SUFFIXES, (SLASH, BLOCK_OPEN)),
    **dict.fromkeys(HASH_SUFFIXES, (HASH,)),
    **dict.fromkeys(DASH_SUFFIXES, (DASH,)),
}
SUPPORTED_SUFFIXES = frozenset(FAMILIES) | {"py"}
SKIPPED_TEXT = re.compile(
    r"^(noqa\b|type:\s*ignore|pragma\b|lint-tests: ok |pii-scan: synthetic|fmt:|eslint|prettier-ignore|@ts-|tslint:"
    r"|istanbul\b|nolint|nosec|pylint:|mypy:|ruff:|shellcheck\b|jshint|go:|coding[:=]|-\*-|SPDX-|Copyright\b|\(c\)"
    r"|©|region\b|endregion\b)",
    re.I,
)
LICENCE_START = re.compile(r"^(Copyright\b|SPDX-|\(c\)|©|Licensed under\b)", re.I)
TODO = re.compile(r"\b(TODO|FIXME)\b(?!\s*\([^)]+\))")
SECTION_HEADER = re.compile(
    r"^(Args|Arguments|Parameters|Returns|Raises|Yields|Examples?|Attributes|Notes?|Usage|See Also)\s*:\s*$"
)
FIELD_PREFIX = re.compile(r"^:\w+(\s+[^\s:]+)?:\s*")
BLOCK_HEADER = re.compile(r"^(if|elif|else|for|while|try|except|finally|with|def|class)\b.*:$")
CODE_LIKE = re.compile(r"(^[\w.]+\(.*\)$|[;{}]$|^(const|let|var|import|return|function|package)\b)")
CODE_CHARS = frozenset("=(){}[]")
PER_LINE_KINDS = ("do-not-use", "modal-verb", "contraction", "latin-abbreviation", "undefined-abbreviation")
QUOTES = "\"'`"


@dataclass(frozen=True)
class Entry:
    line: int
    text: str
    trailing: bool


def _normalise_suffix(suffix: str) -> str:
    name = suffix.lower().lstrip(".")
    if name not in SUPPORTED_SUFFIXES:
        raise ValueError(f"unsupported suffix {suffix!r}; use one of {sorted(SUPPORTED_SUFFIXES)}")
    return name


def _is_python_code(text: str) -> bool:
    first = text.split(maxsplit=1)[0] if text.split() else ""
    if BLOCK_HEADER.match(text) and keyword.iskeyword(first):
        return True
    try:
        ast.parse(text)
    except SyntaxError:
        return False
    return bool(CODE_CHARS & set(text)) or keyword.iskeyword(first)


def _is_other_code(text: str) -> bool:
    return bool(CODE_LIKE.search(text))


def _is_skipped(text: str, python: bool) -> bool:
    if not text or SKIPPED_TEXT.match(text):
        return True
    return _is_python_code(text) if python else _is_other_code(text)


def _balanced(prefix: str) -> bool:
    return all(prefix.count(q) % 2 == 0 for q in QUOTES)


def _next_marker(line: str, pos: int, markers: tuple[str, ...]) -> tuple[int, str]:
    best = (-1, "")
    for marker in markers:
        i = line.find(marker, pos)
        while i >= 0 and line[:i].strip() and not _balanced(line[:i]):
            i = line.find(marker, i + 1)
        if i >= 0 and (best[0] < 0 or i < best[0]):
            best = (i, marker)
    return best


def _scan_line(line: str, markers: tuple[str, ...], in_block: bool) -> tuple[list[str], bool]:
    texts: list[str] = []
    pos = 0
    while pos < len(line):
        if in_block:
            end = line.find("*/", pos)
            texts.append(line[pos:] if end < 0 else line[pos:end])
            if end < 0:
                return texts, True
            in_block, pos = False, end + 2
            continue
        start, marker = _next_marker(line, pos, markers)
        if start < 0:
            break
        if marker == BLOCK_OPEN:
            in_block, pos = True, start + 2
            continue
        texts.append(line[start + len(marker) :])
        break
    return texts, in_block


def _clean(text: str, marker_char: str) -> str:
    return text.strip().lstrip(marker_char + "!*").strip()


def _other_entries(source: str, markers: tuple[str, ...]) -> list[Entry]:
    entries: list[Entry] = []
    in_block = False
    for number, line in enumerate(source.splitlines(), 1):
        if number == 1 and line.startswith("#!"):
            continue
        texts, in_block = _scan_line(line, markers, in_block)
        trailing = bool(line.strip()) and not line.lstrip().startswith(markers)
        entries.extend(Entry(number, _clean(t, "/#-"), trailing) for t in texts)
    return entries


def _python_comments(source: str) -> list[Entry]:
    lines = source.splitlines()
    out: list[Entry] = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type != tokenize.COMMENT:
            continue
        number = tok.start[0]
        if number == 1 and tok.string.startswith("#!"):
            continue
        trailing = bool(lines[number - 1][: tok.start[1]].strip())
        out.append(Entry(number, _clean(tok.string, "#"), trailing))
    return out


def _docstring_entries(first_line: int, value: str) -> list[Entry]:
    out: list[Entry] = []
    in_example = False
    for offset, raw in enumerate(value.splitlines()):
        text = raw.strip()
        if not text:
            in_example = False
            continue
        if text.startswith((">>>", "...")):
            in_example = True
        if in_example or SECTION_HEADER.match(text):
            continue
        out.append(Entry(first_line + offset, FIELD_PREFIX.sub("", text), False))
    return out


def _python_docstrings(tree: ast.AST) -> list[Entry]:
    out: list[Entry] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        head = node.body[0] if node.body else None
        if isinstance(head, ast.Expr) and isinstance(head.value, ast.Constant) and isinstance(head.value.value, str):
            out.extend(_docstring_entries(head.value.lineno, head.value.value))
    return out


def _python_entries(source: str) -> list[Entry]:
    try:
        tree = ast.parse(source)
        return _python_comments(source) + _python_docstrings(tree)
    except (SyntaxError, tokenize.TokenError) as err:
        raise ValueError(f"cannot parse Python: {err}") from err


def _synthetic_markdown(source: str, entries: list[Entry], per_line: bool) -> str:
    lines = [""] * len(source.splitlines())
    trailing_lines = {e.line for e in entries if e.trailing}
    for entry in sorted(entries, key=lambda e: e.line):
        index = entry.line - 1
        isolate = per_line or entry.trailing or entry.line - 1 in trailing_lines
        text = f"- {entry.text}" if isolate and not lines[index] else entry.text
        lines[index] = f"{lines[index]} {text}".strip() if lines[index] else text
    return "\n".join(lines) + "\n"


def _drop_licence(entries: list[Entry]) -> list[Entry]:
    kept: list[Entry] = []
    in_licence = False
    previous = 0
    for entry in sorted(entries, key=lambda e: e.line):
        if entry.trailing:
            kept.append(entry)
            continue
        if not entry.text or entry.line > previous + 1:
            in_licence = False
        previous = entry.line
        if LICENCE_START.match(entry.text):
            in_licence = True
        if not in_licence:
            kept.append(entry)
    return kept


def _todo_findings(entries: list[Entry]) -> list[Finding]:
    return [
        Finding(e.line, "todo-owner", f"'{m.group()}': add the owner or ticket, for example '{m.group()}(name)'")
        for e in entries
        for m in TODO.finditer(e.text)
    ]


def check_source(
    source: str | Path,
    suffix: str,
    profile: str = "code-comment",
    vocab: Mapping[str, str] | None = None,
    glossary: Collection[str] = (),
) -> list[Finding]:
    """Findings for the comments and docstrings of ``source`` (a path or the text), in line order.

    ``suffix`` selects the comment syntax. Python source that does not parse raises ``ValueError``.
    Each comment line is read as its own item, so a finding keeps its real line.
    """
    name = _normalise_suffix(suffix)
    text = source.read_text(encoding="utf-8") if isinstance(source, Path) else source
    python = name == "py"
    entries = _python_entries(text) if python else _other_entries(text, FAMILIES[name])
    kept = [e for e in _drop_licence(entries) if not _is_skipped(e.text, python)]
    per_line = scan(_synthetic_markdown(text, kept, True), profile, vocab, glossary, kinds=PER_LINE_KINDS)
    joined = scan(_synthetic_markdown(text, kept, False), profile, vocab, glossary, kinds=("sentence-length",))
    found = per_line + joined + _todo_findings(kept)
    return sorted(found, key=lambda f: f.line)
