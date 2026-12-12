"""Lint the shape of commit messages (`python -m devkit_lints.commit_lint --file MSG | --range A..B`).

Checks: a `type(scope): subject` header, the type list, a scope when it is required, the subject word limit,
a blank line 2, forbidden trailers, PII through the `devkit_privacy` policy and home paths, and in a range the
author and committer email. `ste_commit` checks the words. Merge commits are skipped. Settings: `[commit]` in
`devkit.toml`. It prints ``<commit>: <code>: <detail>. <fix>`` and exits 1 on a problem, 2 on a bad setting or range.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devkit_lints import resolve_root
from devkit_lints.settings import ConfigError, typed_table
from devkit_privacy.policy import Policy

TYPES = ("feat", "fix", "docs", "refactor", "test", "chore", "build", "ci", "perf", "revert", "style")
DEFAULTS: dict[str, Any] = {
    "types": list(TYPES),
    "scope_required": False,
    "subject_words": 20,
    "forbid_trailers": [],
    "identity_email": "",
}
HEADER = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[\w./-]+)\))?!?: (?P<subject>\S.*)$")
REVERT = re.compile(r'^Revert ".+"$')
TRAILER = re.compile(r"^(?P<key>[A-Za-z][\w-]*): \S")
HOME_PATH = re.compile(r"(?:/Users|/home)/[\w.-]+")
LOG_FORMAT = "%H%x1f%ae%x1f%ce%x1f%B%x1e"
SHA_LENGTH = 7


@dataclass(frozen=True)
class Settings:
    types: tuple[str, ...] = TYPES
    scope_required: bool = False
    subject_words: int = 20
    forbid_trailers: tuple[str, ...] = ()
    identity_email: str = ""
    root: Path | None = None

    @classmethod
    def for_root(cls, root: Path) -> Settings:
        cfg = typed_table(root, "commit", DEFAULTS)
        return cls(
            tuple(cfg["types"]),
            cfg["scope_required"],
            int(cfg["subject_words"]),
            tuple(cfg["forbid_trailers"]),
            cfg["identity_email"],
            root,
        )


@dataclass(frozen=True)
class Problem:
    commit: str
    code: str
    detail: str
    fix: str

    def __str__(self) -> str:
        return f"{self.commit}: {self.code}: {self.detail}. {self.fix}"


def _header(line: str, s: Settings) -> list[tuple[str, str, str]]:
    if REVERT.match(line):
        return []
    match = HEADER.match(line)
    if not match:
        return [("bad-header", "the header is not 'type(scope): subject'", "Write it as 'fix(lints): skip merges'")]
    out = []
    if match["type"] not in s.types:
        out.append(("bad-type", f"type '{match['type']}' is not in the list", f"Use one of {', '.join(s.types)}"))
    if s.scope_required and not match["scope"]:
        out.append(("no-scope", "the header has no scope", "Add a scope, as 'fix(lints): ...'"))
    words = len(match["subject"].split())
    if s.subject_words and words > s.subject_words:
        out.append(("subject-words", f"the subject has {words} words", f"Use {s.subject_words} words or fewer"))
    return out


def _trailers(lines: list[str], s: Settings) -> list[tuple[str, str, str]]:
    forbid = {t.lower() for t in s.forbid_trailers}
    keys = [m["key"] for line in lines[2:] if (m := TRAILER.match(line))]
    return [("trailer", f"trailer '{key}'", "Remove it") for key in keys if "*" in forbid or key.lower() in forbid]


def _pii(text: str, s: Settings) -> list[tuple[str, str, str]]:
    kinds = Policy.for_root(s.root).kinds_in(text) if s.root else []
    found = [*kinds, *(["home path"] if HOME_PATH.search(text) else [])]
    return [("pii", f"{kind} in the message", "Remove it") for kind in found]


def lint_message(text: str, settings: Settings, commit: str = "message") -> list[Problem]:
    """Every problem of one message. A detail names a kind or a key, never a value from the message."""
    lines = text.rstrip("\n").split("\n")
    found = _header(lines[0], settings)
    if len(lines) > 1 and lines[1].strip():
        found.append(("no-blank-line", "line 2 is not blank", "Leave one blank line after the header"))
    found += _trailers(lines, settings) + _pii(text, settings)
    return [Problem(commit, *item) for item in found]


def lint_range(rev_range: str, settings: Settings, root: Path) -> tuple[list[Problem], int]:
    """Problems in the commits of ``rev_range``, newest first, and the count of commits."""
    raw = subprocess.run(
        ["git", "-C", str(root), "log", "--no-merges", f"--format={LOG_FORMAT}", rev_range],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    records = [r.strip("\n").split("\x1f", 3) for r in raw.split("\x1e") if r.strip()]
    out: list[Problem] = []
    for sha, author, committer, body in records:
        short = sha[:SHA_LENGTH]
        if settings.identity_email:
            for who in sorted({author, committer} - {settings.identity_email}):
                kind = "author" if who == author else "committer"
                out.append(Problem(short, "identity", f"the {kind} email is not the one set", "Commit as it"))
        out += lint_message(body, settings, short)
    return out, len(records)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--file", type=Path, help="message file, or - for stdin")
    what.add_argument("--range", dest="rev_range", help="git revision range, as main..HEAD")
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    try:
        settings = Settings.for_root(root)
        if args.rev_range:
            problems, count = lint_range(args.rev_range, settings, root)
        else:
            text = sys.stdin.read() if str(args.file) == "-" else args.file.read_text(encoding="utf-8")
            problems, count = lint_message(text, settings), 1
    except ConfigError as exc:
        print(f"commit-lint: {exc}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        print(f"commit-lint: git log failed: {exc.stderr.strip()[:200]}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print(f"commit-lint: {len(problems)} problems in {count} commits")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
