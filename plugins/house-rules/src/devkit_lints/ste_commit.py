"""Check commit messages against Simplified Technical English (`python -m devkit_lints.ste_commit --range A..B`).

It prints ``<sha7>:<line>: rule kind detail`` for each finding and exits 1 when it finds one. The subject kinds are
subject-length, subject-mood, subject-full-stop and body-separator. The body goes through ``ste_check`` with the
``commit-message`` profile. Comment lines, text after the scissors line and trailers are skipped.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Collection, Mapping
from dataclasses import dataclass

from devkit_lints import ste_check
from devkit_lints.ste_check import Finding

RULE = "SD-10.7"
SUBJECT_LIMIT = 72
SHA_LENGTH = 7
SCISSORS = "# ------------------------ >8 ------------------------"
LOG_FORMAT = "%x00%H%n%B"
PREFIX = re.compile(r"^\w+(\([^)]*\))?!?:\s*")
TRAILER = re.compile(r"^[A-Za-z][\w-]*: \S")
MOOD_SUFFIXES = ("ed", "ing")
PROSE_LABELS = frozenset({"note", "notes", "warning", "example", "usage", "tip", "summary", "todo"})
SUBJECT_WORD_KINDS = ("do-not-use", "modal-verb", "contraction", "latin-abbreviation")
THIRD_PERSON_VERBS = frozenset(
    [
        "adds",
        "updates",
        "fixes",
        "removes",
        "changes",
        "makes",
        "uses",
        "moves",
        "renames",
        "drops",
        "sets",
        "creates",
        "deletes",
        "improves",
        "implements",
        "handles",
        "prevents",
        "allows",
        "enables",
        "supports",
        "introduces",
        "refactors",
        "reverts",
        "corrects",
        "ensures",
        "splits",
        "merges",
        "checks",
        "runs",
        "reads",
        "writes",
        "returns",
        "keeps",
        "stops",
        "skips",
    ]
)
EXEMPT_ENDINGS = ("ss", "us", "is")
EXEMPT_WORDS = frozenset(
    {
        "embed",
        "need",
        "proceed",
        "feed",
        "seed",
        "speed",
        "succeed",
        "exceed",
        "bleed",
        "breed",
        "shed",
        "bring",
        "string",
        "ping",
        "thing",
        "sing",
        "wring",
        "sling",
        "spring",
        "swing",
        "ring",
        "king",
        "sting",
        "cling",
        "fling",
        "alias",
        "canvas",
        "bias",
        "gas",
        "bus",
        "lens",
        "news",
        "chaos",
        "plus",
        "this",
    }
)
SUBJECT_KINDS = frozenset({"subject-length", "subject-mood", "subject-full-stop", "body-separator"})


@dataclass(frozen=True)
class CommitFinding(Finding):
    @property
    def rule(self) -> str:
        return RULE if self.kind in SUBJECT_KINDS else super().rule


def _clean_lines(text: str) -> list[str]:
    out: list[str] = []
    cut = False
    for line in text.splitlines():
        cut = cut or line.rstrip() == SCISSORS
        out.append("" if cut or line.startswith("#") else line)
    return out


def _is_trailer(line: str) -> bool:
    return bool(TRAILER.match(line)) and line.split(":", 1)[0].lower() not in PROSE_LABELS


def _blank_trailers(lines: list[str]) -> list[str]:
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    start = end
    while start and lines[start - 1].strip():
        start -= 1
    block = lines[start:end]
    if start > 1 and block and all(_is_trailer(item) for item in block):
        return [*lines[:start], *([""] * len(block)), *lines[end:]]
    return lines


def _is_non_imperative(subject: str) -> bool:
    words = PREFIX.sub("", subject).split()
    word = re.sub(r"\W+$", "", words[0].lower()) if words else ""
    if word in THIRD_PERSON_VERBS:
        return True
    if not word.endswith(MOOD_SUFFIXES) or word in EXEMPT_WORDS:
        return False
    return not word.endswith(EXEMPT_ENDINGS)


def _subject_findings(subject: str, second: str | None) -> list[Finding]:
    out: list[Finding] = []
    if len(subject) > SUBJECT_LIMIT:
        out.append(CommitFinding(1, "subject-length", f"{len(subject)} characters (max {SUBJECT_LIMIT})"))
    if _is_non_imperative(subject):
        out.append(CommitFinding(1, "subject-mood", "start with a verb in the imperative mood"))
    if subject.rstrip().endswith("."):
        out.append(CommitFinding(1, "subject-full-stop", "remove the full stop"))
    if second:
        out.append(CommitFinding(2, "body-separator", "leave line 2 blank"))
    return out


def check_message(
    text: str,
    profile: str = ste_check.COMMIT_PROFILE,
    vocab: Mapping[str, str] | None = None,
    glossary: Collection[str] = (),
) -> list[Finding]:
    """Findings for one commit message, in line order. The body uses ``profile``, ``vocab`` and ``glossary``."""
    lines = _clean_lines(text)
    if not lines:
        return []
    findings = _subject_findings(lines[0], lines[1].strip() if len(lines) > 1 else None)
    findings.extend(ste_check.scan(PREFIX.sub("", lines[0]) + "\n", profile, vocab, glossary, kinds=SUBJECT_WORD_KINDS))
    body = "\n".join(["", *_blank_trailers(lines)[1:]])
    findings.extend(ste_check.scan(body, profile, vocab, glossary))
    return sorted(findings, key=lambda f: f.line)


def parse_log(raw: str) -> list[tuple[str, str]]:
    """Split ``git log --format=LOG_FORMAT`` output into ``(sha7, message)`` pairs."""
    out: list[tuple[str, str]] = []
    for chunk in raw.split("\x00"):
        sha, _, message = chunk.partition("\n")
        if sha.strip():
            out.append((sha.strip()[:SHA_LENGTH], message))
    return out


def labelled_findings(commits: list[tuple[str, str]]) -> list[tuple[str, Finding]]:
    """Each finding of each ``(sha7, message)`` pair, with its ``sha7``."""
    return [(sha, f) for sha, message in commits for f in check_message(message)]


def format_findings(commits: list[tuple[str, str]]) -> list[str]:
    """One output line per finding of each ``(sha7, message)`` pair."""
    return [f.format(sha) for sha, f in labelled_findings(commits)]


def read_log(revision_range: str) -> str:
    return subprocess.run(
        ["git", "log", "--no-merges", f"--format={LOG_FORMAT}", revision_range],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def check_range(revision_range: str) -> list[tuple[str, Finding]]:
    """Findings for the commits in ``revision_range``, each with its ``sha7``. Merge commits are skipped."""
    return labelled_findings(parse_log(read_log(revision_range)))


def _error_text(err: Exception) -> str:
    stderr = getattr(err, "stderr", None)
    return str(stderr).strip() if stderr else str(err)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ste_commit", description=__doc__)
    ap.add_argument("--range", required=True, dest="revision_range", help="a git range such as main..HEAD")
    ap.add_argument("--format", default="text", choices=("text", "json"), dest="output")
    try:
        args = ap.parse_args(argv)
    except SystemExit as err:
        return int(err.code or 0)
    try:
        found = check_range(args.revision_range)
    except (subprocess.CalledProcessError, OSError) as err:
        print(f"ste_commit: {_error_text(err)}", file=sys.stderr)
        return ste_check.USAGE_ERROR
    ste_check.emit(found, args.output)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
