from __future__ import annotations

from collections.abc import Callable
from typing import Any

from devkit_config.yaml_dump import dump
from devkit_config.yaml_scalar import (
    MAX_DEPTH,
    Flow,
    Unclosed,
    YamlError,
    add_key,
    check_plain,
    quoted,
    resolve,
    strip_comment,
)

__all__ = ["MAX_BYTES", "MAX_NODES", "YamlError", "dump", "load"]

MAX_BYTES = 2_000_000
MAX_NODES = 200_000
CHOMP = {"": "clip", "-": "strip", "+": "keep"}
FLOW_OPEN = frozenset("[{,:")
DOC_MARKS = frozenset({"---", "..."})


def load(text: str, *, source: str = "<yaml>") -> Any:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise YamlError(f"{source}: the file is larger than {MAX_BYTES} bytes")
    parser = _Block(text)
    try:
        return parser.document()
    except YamlError as exc:
        raise YamlError(f"{source}:{parser.line_no()}: {exc}") from None


def _indent(line: str) -> int:
    body = line.lstrip(" ")
    if body.startswith("\t"):
        raise YamlError("a tab is not allowed in indentation")
    return len(line) - len(body)


def _is_dash(content: str) -> bool:
    return content == "-" or content.startswith("- ")


def find_key(content: str) -> tuple[object, str] | None:
    if content.startswith("? "):
        raise YamlError("complex keys are not supported")
    if content[:1] in "\"'":
        return _quoted_key(content)
    if content[:1] in "[{#":
        return None
    body = strip_comment(content)
    idx = body.find(": ")
    if idx < 0 and body.endswith(":"):
        idx = len(body) - 1
    if idx < 0:
        return None
    key = body[:idx].rstrip()
    if not key:
        return None
    check_plain(key)
    return resolve(key), content[idx + 1 :].strip()


def _quoted_key(content: str) -> tuple[object, str] | None:
    try:
        key, end = quoted(content, 0)
    except YamlError:
        return None
    rest = content[end:]
    if rest.startswith(":") and (len(rest) == 1 or rest[1] in " \t"):
        return key, rest[1:].strip()
    return None


def cut_flow_comment(line: str) -> str:
    quote = ""
    prev = ""
    for i, char in enumerate(line):
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'" and (not prev or prev in FLOW_OPEN):
            quote = char
        elif char == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
        if not char.isspace():
            prev = char
    return line.rstrip()


def fold(lines: list[str]) -> str:
    out = ""
    pending = 0
    prev_more = False
    started = False
    for line in lines:
        if line == "":
            pending += 1
            continue
        more = line[:1] in " \t"
        if not started:
            out += "\n" * pending
        elif pending == 0:
            out += "\n" if (more or prev_more) else " "
        else:
            out += "\n" * (pending + (1 if (more or prev_more) else 0))
        out += line
        prev_more, pending, started = more, 0, True
    return out


def chomp(body_lines: list[str], mode: str, folded: bool) -> str:
    trailing = 0
    while body_lines and body_lines[-1] == "":
        body_lines = body_lines[:-1]
        trailing += 1
    body = fold(body_lines) if folded else "\n".join(body_lines)
    if not body:
        return "\n" * trailing if mode == "keep" else ""
    if mode == "strip":
        return body
    return body + "\n" * (trailing + 1 if mode == "keep" else 1)


class _Block:
    def __init__(self, text: str) -> None:
        self.lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        self.pos = 0
        self.nodes = 0
        self.last = 0
        self.started = False

    def line_no(self) -> int:
        return self.last + 1

    def _next(self) -> int | None:
        while self.pos < len(self.lines):
            body = self.lines[self.pos].strip()
            if body and not body.startswith("#"):
                self.last = self.pos
                if self.started and self.lines[self.pos].rstrip() in DOC_MARKS:
                    raise YamlError("a second document starts here; one document only")
                return self.pos
            self.pos += 1
        return None

    def _count(self) -> None:
        self.nodes += 1
        if self.nodes > MAX_NODES:
            raise YamlError(f"the file has more than {MAX_NODES} values")

    def document(self) -> object:
        first = self._next()
        if first is not None and self.lines[first].startswith("%"):
            raise YamlError("YAML directives are not supported")
        if first is not None and self.lines[first].rstrip() == "---":
            self.pos += 1
        self.started = True
        value = self._node(-1, 0)
        rest = self._next()
        if rest is not None:
            raise YamlError(f"unexpected text: {self.lines[rest].strip()[:40]!r} (one document only)")
        return value

    def _node(self, parent: int, depth: int) -> object:
        if depth > MAX_DEPTH:
            raise YamlError(f"the value nests deeper than {MAX_DEPTH} levels")
        p = self._next()
        if p is None or _indent(self.lines[p]) <= parent:
            return None
        ind = _indent(self.lines[p])
        content = self.lines[p][ind:]
        if _is_dash(content):
            return self._seq(ind, depth)
        if find_key(content) is not None:
            return self._map(ind, depth)
        self.pos = p + 1
        return self._inline(content, parent, depth)

    def _map(self, ind: int, depth: int) -> dict[object, object]:
        out: dict[object, object] = {}
        while (p := self._next()) is not None and _indent(self.lines[p]) == ind:
            split = find_key(self.lines[p][ind:])
            if split is None:
                raise YamlError(f"expected 'key: value', got {self.lines[p].strip()[:40]!r}")
            self.pos = p + 1
            self._count()
            add_key(out, split[0], self._value(split[1], ind, depth, same_seq=True))
        self._check_dedent(ind)
        return out

    def _seq(self, ind: int, depth: int) -> list[object]:
        items: list[object] = []
        while (p := self._next()) is not None and _indent(self.lines[p]) == ind and _is_dash(self.lines[p][ind:]):
            content = self.lines[p][ind:]
            self._count()
            items.append(self._item(p, ind, content, depth))
        self._check_dedent(ind)
        return items

    def _item(self, p: int, ind: int, content: str, depth: int) -> object:
        after = content[1:]
        stripped = after.lstrip(" ")
        if _is_dash(stripped) or find_key(stripped) is not None:
            self.lines[p] = " " * (ind + 1 + len(after) - len(stripped)) + stripped
            return self._node(ind, depth + 1)
        self.pos = p + 1
        return self._value(stripped, ind, depth, same_seq=False)

    def _check_dedent(self, ind: int) -> None:
        p = self._next()
        if p is not None and _indent(self.lines[p]) > ind:
            raise YamlError(f"bad indentation: {self.lines[p].strip()[:40]!r}")

    def _value(self, rest: str, ind: int, depth: int, *, same_seq: bool) -> object:
        if rest and not rest.startswith("#"):
            return self._inline(rest, ind, depth)
        p = self._next()
        if p is None:
            return None
        line_ind = _indent(self.lines[p])
        if line_ind > ind:
            return self._node(ind, depth + 1)
        if same_seq and line_ind == ind and _is_dash(self.lines[p][ind:]):
            return self._seq(ind, depth + 1)
        return None

    def _inline(self, rest: str, parent: int, depth: int) -> object:
        head = rest[:1]
        if head in "|>":
            return self._block_scalar(rest, parent)
        if head in "\"'":
            return self._gather(rest, self._closed_quote, str)
        if head in "[{":
            return self._gather(cut_flow_comment(rest), lambda text: Flow(text).parse(), cut_flow_comment)
        return self._plain(rest, parent)

    def _gather(self, first: str, parse: Callable[[str], object], clean: Callable[[str], str]) -> object:
        text = first
        while True:
            try:
                return parse(text)
            except Unclosed:
                if self.pos >= len(self.lines):
                    raise
                text += "\n" + clean(self.lines[self.pos])
                self.pos += 1

    def _closed_quote(self, text: str) -> object:
        value, end = quoted(text, 0)
        tail = text[end:].strip()
        if tail and not tail.startswith("#"):
            raise YamlError(f"unexpected text after a quoted value: {tail[:20]!r}")
        return value

    def _plain(self, first: str, parent: int) -> object:
        text = strip_comment(first)
        blank = 0
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            body = line.strip()
            if not body:
                blank += 1
                self.pos += 1
                continue
            if _indent(line) <= parent or body.startswith("#"):
                break
            text += ("\n" * blank if blank else " ") + strip_comment(body)
            blank = 0
            self.pos += 1
        check_plain(text)
        return resolve(text)

    def _block_scalar(self, header: str, parent: int) -> str:
        flags = strip_comment(header)[1:].strip()
        if flags not in CHOMP:
            raise YamlError(f"block scalar flags {flags!r} are not supported; use |, |-, |+, >, >- or >+")
        raw: list[str] = []
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if line.strip() and _indent(line) <= parent:
                break
            raw.append(line)
            self.pos += 1
        filled = [line for line in raw if line.strip()]
        block = min((_indent(line) for line in filled[:1]), default=0)
        body = [line[block:] if line.strip() else "" for line in raw]
        if any(line.strip() and _indent(line) < block for line in raw):
            raise YamlError("a block scalar line is less indented than its first line")
        return chomp(body, CHOMP[flags], folded=header.startswith(">"))
