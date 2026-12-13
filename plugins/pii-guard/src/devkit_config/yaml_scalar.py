from __future__ import annotations

import re

MAX_DEPTH = 40
MAX_NUMBER_CHARS = 400

NULLS = frozenset({"", "~", "null", "Null", "NULL"})
TRUES = frozenset({"true", "True", "TRUE", "yes", "Yes", "YES", "on", "On", "ON"})
FALSES = frozenset({"false", "False", "FALSE", "no", "No", "NO", "off", "Off", "OFF"})
INT_RE = re.compile(r"[-+]?(?:0|[1-9][0-9_]*)")
FLOAT_RE = re.compile(r"[-+]?[0-9][0-9_]*\.[0-9_]*(?:[eE][-+][0-9]+)?|\.[0-9][0-9_]*(?:[eE][-+][0-9]+)?")
INF_RE = re.compile(r"[-+]?\.(?:inf|Inf|INF)")
NAN_RE = re.compile(r"\.(?:nan|NaN|NAN)")
AMBIGUOUS_RE = re.compile(
    r"[-+]?0[0-9_]+|[-+]?0[xob][0-9a-fA-F_]+|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+(?:\.[0-9_]*)?"
    r"|[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}(?:[Tt ].*)?|<<|="
)
REFUSED_START = frozenset("&*!%@`|>")
ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\x85",
    "_": "\xa0",
}
HEX_LEN = {"x": 2, "u": 4, "U": 8}
FLOW_END = ",]}"


class YamlError(ValueError):
    pass


class Unclosed(YamlError):
    pass


def resolve(text: str, *, as_text: bool = False) -> object:
    if text in NULLS:
        return None
    if text in TRUES or text in FALSES:
        return text in TRUES
    if len(text) > MAX_NUMBER_CHARS and (INT_RE.fullmatch(text) or FLOAT_RE.fullmatch(text)):
        raise YamlError(f"a number has more than {MAX_NUMBER_CHARS} characters; put it in quotes")
    if INT_RE.fullmatch(text):
        return int(text.replace("_", ""))
    if FLOAT_RE.fullmatch(text):
        return float(text.replace("_", ""))
    if INF_RE.fullmatch(text):
        return float("-inf") if text.startswith("-") else float("inf")
    if NAN_RE.fullmatch(text):
        return float("nan")
    if AMBIGUOUS_RE.fullmatch(text) and not as_text:
        raise YamlError(f"the plain value {text!r} is ambiguous; put it in quotes")
    return text


def check_plain(text: str) -> None:
    if text[:1] in REFUSED_START:
        raise YamlError(f"anchors, aliases, tags and reserved marks are not supported: {text[:20]!r}")
    if text.startswith(("-", "?", ":")) and (len(text) == 1 or text[1] == " "):
        raise YamlError(f"a plain value cannot start with {text[:1]!r} and a space")
    if ": " in text or text.endswith(":"):
        raise YamlError(f"a mapping value is not allowed here: {text[:40]!r}")


def strip_comment(text: str) -> str:
    cuts = [i for i in (text.find(" #"), text.find("\t#")) if i >= 0]
    return (text[: min(cuts)] if cuts else text).rstrip()


def _escape(text: str, i: int) -> tuple[str, int]:
    code = text[i]
    if code in HEX_LEN:
        digits = text[i + 1 : i + 1 + HEX_LEN[code]]
        if len(digits) != HEX_LEN[code] or not all(c in "0123456789abcdefABCDEF" for c in digits):
            raise YamlError(f"bad \\{code} escape in a double-quoted value")
        return chr(int(digits, 16)), i + 1 + HEX_LEN[code]
    if code not in ESCAPES:
        raise YamlError(f"unknown escape \\{code} in a double-quoted value")
    return ESCAPES[code], i + 1


def _line_break(text: str, i: int, out: list[str]) -> int:
    while out and out[-1] in " \t":
        out.pop()
    blank = 0
    while True:
        i = _skip_break(text, i + 1)
        if i < len(text) and text[i] == "\n":
            blank += 1
            continue
        out.append("\n" * blank if blank else " ")
        return i


def double_quoted(text: str, start: int) -> tuple[str, int]:
    out: list[str] = []
    i = start + 1
    while i < len(text):
        char = text[i]
        if char == '"':
            return "".join(out), i + 1
        if char == "\n":
            i = _line_break(text, i, out)
            continue
        if char == "\\" and i + 1 < len(text) and text[i + 1] == "\n":
            i = _skip_break(text, i + 2)
            continue
        if char == "\\" and i + 1 < len(text):
            piece, i = _escape(text, i + 1)
            out.append(piece)
            continue
        out.append(char)
        i += 1
    raise Unclosed("a double-quoted value has no closing quote")


def _skip_break(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t":
        i += 1
    return i


def single_quoted(text: str, start: int) -> tuple[str, int]:
    out: list[str] = []
    i = start + 1
    while i < len(text):
        if text[i] == "'" and text[i + 1 : i + 2] == "'":
            out.append("'")
            i += 2
            continue
        if text[i] == "'":
            return "".join(out), i + 1
        if text[i] == "\n":
            i = _line_break(text, i, out)
            continue
        out.append(text[i])
        i += 1
    raise Unclosed("a single-quoted value has no closing quote")


def quoted(text: str, start: int) -> tuple[str, int]:
    return double_quoted(text, start) if text[start] == '"' else single_quoted(text, start)


class Flow:
    def __init__(self, text: str, max_nodes: int = 200_000, used: int = 0, *, as_text: bool = False) -> None:
        self.text = text
        self.as_text = as_text
        self.i = 0
        self.count = 0
        self.max_nodes = max_nodes
        self.used = used

    def parse(self) -> object:
        value = self._node(0)
        self._space()
        if self.i < len(self.text):
            raise YamlError(f"unexpected text after a flow value: {self.text[self.i : self.i + 20]!r}")
        return value

    def _space(self) -> None:
        while self.i < len(self.text) and self.text[self.i] in " \t\n":
            self.i += 1

    def _node(self, depth: int) -> object:
        if depth > MAX_DEPTH:
            raise YamlError(f"the value nests deeper than {MAX_DEPTH} levels")
        self.count += 1
        if self.used + self.count > self.max_nodes:
            raise YamlError(f"the file has more than {self.max_nodes} values")
        self._space()
        char = self.text[self.i : self.i + 1]
        if not char:
            raise Unclosed("a flow value ends too early")
        if char == "[":
            return self._seq(depth)
        if char == "{":
            return self._map(depth)
        if char in ('"', "'"):
            value, self.i = quoted(self.text, self.i)
            return value
        return self._plain()

    def _plain(self) -> object:
        start = self.i
        while self.i < len(self.text) and self.text[self.i] not in FLOW_END and not self._at_colon():
            self.i += 1
        text = " ".join(self.text[start : self.i].split())
        if not text:
            raise YamlError("an empty entry in a flow value")
        if text[:1] in REFUSED_START or text[:1] in "[{#":
            raise YamlError(f"unsupported flow entry: {text[:20]!r}")
        return resolve(text, as_text=self.as_text)

    def _at_colon(self) -> bool:
        return self.text[self.i] == ":" and self.text[self.i + 1 : self.i + 2] in ("", " ", "\n", ",", "]", "}")

    def _close(self, end: str) -> bool:
        self._space()
        if self.i >= len(self.text):
            raise Unclosed(f"a flow value has no closing {end!r}")
        if self.text[self.i] == end:
            self.i += 1
            return True
        return False

    def _comma(self, end: str) -> bool:
        if self._close(end):
            return True
        if self.text[self.i] != ",":
            raise YamlError(f"expected ',' or {end!r} in a flow value")
        self.i += 1
        return self._close(end)

    def _seq(self, depth: int) -> list[object]:
        self.i += 1
        items: list[object] = []
        if self._close("]"):
            return items
        while True:
            items.append(self._node(depth + 1))
            self._space()
            if self.i < len(self.text) and self._at_colon():
                raise YamlError("a single-pair mapping inside a flow list is not supported")
            if self._comma("]"):
                return items

    def _map(self, depth: int) -> dict[object, object]:
        self.i += 1
        out: dict[object, object] = {}
        if self._close("}"):
            return out
        while True:
            key = self._node(depth + 1)
            self._space()
            value: object = None
            if self.i < len(self.text) and self._at_colon():
                self.i += 1
                value = None if self._peek_end() else self._node(depth + 1)
            add_key(out, key, value)
            if self._comma("}"):
                return out

    def _peek_end(self) -> bool:
        self._space()
        return self.text[self.i : self.i + 1] in ("", ",", "}")


def add_key(out: dict[object, object], key: object, value: object) -> None:
    if isinstance(key, list | dict):
        raise YamlError("a list or a mapping cannot be a key")
    if key in out:
        raise YamlError(f"duplicate key {key!r}")
    out[key] = value
