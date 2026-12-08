"""Import a Markdown source whose lines are wrapped in backticks (`python -m devkit_lints.ste_import`).

``ste_import SRC DEST`` strips one wrapper of 1 or 2 backticks and its pad space from each line, drops the blank
separator lines and puts one blank line around headings, fences, tables and lists. DEST starts with the lint-style
off line. ``ste_import --check DIR`` exits 1 when a wrapped line remains in a Markdown file of DIR, else 0.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

OFF_LINE = "<!-- lint-style: off imported standard with counter-examples -->"
WRAPPER = re.compile(r"^(`{1,2})(?!`)(.+)\1$")
BACKTICK_RUN = re.compile(r"`+")
FENCE_OPEN = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
FENCE_CLOSE = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*$")
KINDS = (
    ("heading", re.compile(r"^#{1,6}\s")),
    ("table", re.compile(r"^\|")),
    ("list", re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")),
    ("quote", re.compile(r"^>")),
)
TIGHT = {"table", "list", "quote"}
USAGE = "usage: ste_import SRC DEST | ste_import --check DIR"


def unwrap(line: str) -> str:
    """Return ``line`` without one backtick wrapper and its pad space, or ``line`` when it has no wrapper."""
    match = WRAPPER.match(line)
    if not match:
        return line
    size = len(match.group(1))
    content = match.group(2)
    if any(len(run) == size for run in BACKTICK_RUN.findall(content)):
        return line
    if content.startswith(" ") and content.endswith(" ") and content.strip():
        return content[1:-1]
    return content


def _kind_of(line: str) -> str:
    return next((name for name, pattern in KINDS if pattern.match(line)), "text")


def _closes(line: str, fence: str) -> bool:
    match = FENCE_CLOSE.match(line)
    if match is None:
        return False
    marker = match.group(1)
    return marker[0] == fence[0] and len(marker) >= len(fence)


class Scanner:
    """Turns raw lines into ``(kind, line)`` pairs and tracks the open fence."""

    def __init__(self) -> None:
        self.fence: str | None = None
        self.wrapped = False

    def feed(self, raw: str) -> tuple[str, str] | None:
        if self.fence is not None and not self.wrapped:
            line = raw
        elif not raw.strip():
            return None
        else:
            line = unwrap(raw)
        if self.fence is None:
            return self._outside(raw, line)
        if _closes(line, self.fence):
            self.fence = None
            return "close", line
        return "code", line

    def _outside(self, raw: str, line: str) -> tuple[str, str]:
        opened = FENCE_OPEN.match(line)
        if not opened:
            return _kind_of(line), line
        self.fence = opened.group(1)
        self.wrapped = line != raw
        return "open", line


def _needs_blank(previous: str, kind: str) -> bool:
    if previous in {"open", "code"} and kind in {"code", "close"}:
        return False
    return not (previous == kind and kind in TIGHT)


def convert(text: str) -> str:
    """Return ``text`` unwrapped and re-spaced, with the lint-style off line first."""
    scanner = Scanner()
    entries = [entry for raw in text.splitlines() if (entry := scanner.feed(raw))]
    if not entries or entries[0][1] != OFF_LINE:
        entries.insert(0, ("text", OFF_LINE))
    lines: list[str] = []
    previous = ""
    for kind, line in entries:
        if previous and _needs_blank(previous, kind):
            lines.append("")
        lines.append(line)
        previous = kind
    return "\n".join(lines) + "\n"


def wrapped_lines(text: str) -> list[int]:
    """Line numbers of lines that still carry a backtick wrapper, outside code blocks."""
    scanner = Scanner()
    found: list[int] = []
    for number, raw in enumerate(text.splitlines(), 1):
        entry = scanner.feed(raw)
        if entry and entry[0] != "code" and entry[1] != raw:
            found.append(number)
    return found


def check_dir(folder: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted(folder.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        problems.extend(f"{path}:{n}: wrapped line" for n in wrapped_lines(text))
    return problems


def _run_check(folder: Path) -> int:
    if not folder.is_dir():
        print(f"not a folder: {folder}", file=sys.stderr)
        return 2
    problems = check_dir(folder)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


def _run_import(src: Path, dest: Path) -> int:
    if not src.is_file():
        print(f"not a file: {src}", file=sys.stderr)
        return 2
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(convert(src.read_text(encoding="utf-8")), encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 2 and args[0] == "--check":
        return _run_check(Path(args[1]))
    if len(args) == 2 and not args[0].startswith("--"):
        return _run_import(Path(args[0]), Path(args[1]))
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
