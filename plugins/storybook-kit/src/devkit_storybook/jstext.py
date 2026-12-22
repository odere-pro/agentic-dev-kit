from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

START = re.compile(r"""["'`]|(?<!:)//|/\*|<!--""")
STRINGS = {
    '"': re.compile(r'"[^"\\\n]*+(?:\\.[^"\\\n]*+)*+"'),
    "'": re.compile(r"'[^'\\\n]*+(?:\\.[^'\\\n]*+)*+'"),
    "`": re.compile(r"`[^`\\]*+(?:\\.[^`\\]*+)*+`", re.DOTALL),
}
CLOSERS = {"/*": "*/", "<!--": "-->"}
NOT_NEWLINE = re.compile(r"[^\n]")
BRACKETS = re.compile(r"[()\[\]{}]")
SPLITS = re.compile(r"[()\[\]{},]")
ENDS = re.compile(r"[()\[\]{},;]")
OPEN = frozenset("([{")
QUOTED = re.compile(r"""(["'`])([^"'`\n]*)\1""")
FIELD = re.compile(r"""\s*(?:async\s+)?(["']?)([\w$-]+)\1\s*(?=[:(,}]|$)""")

Span = tuple[int, int]


@dataclass(frozen=True)
class Source:
    rel: str
    text: str
    code: str
    mask: str

    def line(self, offset: int) -> int:
        return self.text.count("\n", 0, offset) + 1


def blank(text: str) -> str:
    return NOT_NEWLINE.sub(" ", text)


def _comment_end(text: str, start: int, opener: str) -> int:
    if opener == "//":
        end = text.find("\n", start)
        return len(text) if end < 0 else end
    closer = CLOSERS[opener]
    end = text.find(closer, start + len(opener))
    return -1 if end < 0 else end + len(closer)


def _tokens(text: str) -> Iterator[tuple[int, int, bool]]:
    pos = 0
    last = {opener: text.rfind(closer) for opener, closer in CLOSERS.items()}
    while found := START.search(text, pos):
        start, opener = found.start(), found.group()
        pos = found.end()
        if opener in STRINGS:
            whole = STRINGS[opener].match(text, start)
            if whole:
                pos = whole.end()
                yield start, pos, True
        elif start < last.get(opener, len(text)):
            end = _comment_end(text, start, opener)
            if end > 0:
                pos = end
                yield start, pos, False


def source(rel: str, text: str) -> Source:
    code: list[str] = []
    mask: list[str] = []
    pos = 0
    for start, end, is_string in _tokens(text):
        plain, token = text[pos:start], text[start:end]
        code += [plain, token if is_string else blank(token)]
        mask += [plain, token[0] + blank(token[1:-1]) + token[-1] if is_string else blank(token)]
        pos = end
    return Source(rel, text, "".join([*code, text[pos:]]), "".join([*mask, text[pos:]]))


def close(mask: str, start: int) -> int:
    depth = 0
    for found in BRACKETS.finditer(mask, start):
        depth += 1 if found.group() in OPEN else -1
        if depth <= 0:
            return found.start()
    return len(mask)


def value_end(mask: str, start: int) -> int:
    depth = 0
    for found in ENDS.finditer(mask, start):
        char = found.group()
        if char in ",;":
            if depth == 0:
                return found.start()
            continue
        depth += 1 if char in OPEN else -1
        if depth < 0:
            return found.start()
    return len(mask)


def elements(src: Source, start: int) -> list[Span]:
    end = close(src.mask, start)
    out: list[Span] = []
    depth, pos = 0, start + 1
    for found in SPLITS.finditer(src.mask, start + 1, end):
        char = found.group()
        if char != ",":
            depth += 1 if char in OPEN else -1
        elif depth == 0:
            out.append((pos, found.start()))
            pos = found.end()
    out.append((pos, end))
    return [span for span in out if src.code[span[0] : span[1]].strip()]


def fields(src: Source, start: int) -> dict[str, Span]:
    out: dict[str, Span] = {}
    for begin, end in elements(src, start):
        found = FIELD.match(src.code, begin, end)
        if found:
            at = found.end()
            out.setdefault(found.group(2), (at + 1 if src.code[at : at + 1] == ":" else begin, end))
    return out


def quoted(src: Source, span: Span) -> list[str]:
    return [found.group(2) for found in QUOTED.finditer(src.code, *span)]


def blocks(src: Source, opener: re.Pattern[str]) -> Iterator[Span]:
    end = 0
    for found in opener.finditer(src.code):
        start = found.end() - 1
        if start >= end:
            end = close(src.mask, start)
            yield start, end
