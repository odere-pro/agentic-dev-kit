from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Any

from devkit_context.finding import FAIL, NOTE, WARN, Finding
from devkit_context.git import TimeLog
from devkit_context.index import entry_of
from devkit_lints.lint_context import size_problem
from devkit_lints.lint_frontmatter import Scope, file_problems, is_exempt
from devkit_lints.lint_links import CODE_SPAN, Doc, Repo, check_links, check_paths, split_doc
from devkit_lints.settings import CONTEXT_DEFAULTS
from devkit_lints.structure_tables import file_table_problems

NAMED = re.compile(r"^[\w.-]+(?:/[\w.-]+)*\.\w+$")
QUOTED = re.compile(r"'([^']*)'")
Code = tuple[str, ...] | None


def _quoted(message: str) -> str:
    match = QUOTED.search(message)
    return match.group(1) if match else ""


def front_findings(scope: Scope | None, rel: str) -> list[Finding]:
    if scope is None or is_exempt(scope, rel):
        return []
    return [Finding(rel, "CV-01", FAIL, f"{f.code} {f.message}") for f in file_problems(scope, rel)]


def link_findings(root: Path, rel: str, doc: Doc) -> list[Finding]:
    repo, path = Repo(root), root / rel
    out = [
        Finding(rel, "CV-02", FAIL, f"line {no}: the link '{_quoted(m)}' leads to no file")
        for no, m in check_links(repo, path, doc)
    ]
    out += [
        Finding(rel, "CV-03", FAIL, f"line {no}: the path '{_quoted(m)}' does not exist")
        for no, m in check_paths(repo, path, doc)
    ]
    return out


def named_files(root: Path, rel: str, doc: Doc) -> list[str]:
    spans = (s.strip() for _, raw in doc.prose for s in CODE_SPAN.findall(raw))
    out: list[str] = []
    for span in spans:
        if not NAMED.match(span):
            continue
        near = posixpath.normpath(posixpath.join(posixpath.dirname(rel), span))
        found = near if (root / near).is_file() else span if (root / span).is_file() else None
        found = None if found == rel else found
        if found and found not in out:
            out.append(found)
    return sorted(out)


def stale_findings(root: Path, rel: str, doc: Doc, git: TimeLog) -> list[Finding]:
    own = git.last_time(rel)
    if own is None:
        return []
    newer = [n for n in named_files(root, rel, doc) if (t := git.last_time(n)) is not None and t > own]
    if not newer:
        return []
    names = ", ".join(newer)
    return [Finding(rel, "CV-04", WARN, f"{len(newer)} named files have a newer commit than the document: {names}")]


def folder_findings(root: Path, rel: str, lines: int, limits: dict[str, Any], code: Code) -> list[Finding]:
    if posixpath.basename(rel) != "AGENTS.md":
        return []
    found = size_problem(rel, lines, limits)
    out = [Finding(rel, "CV-06", FAIL, f"{found.code} {found.text}")] if found else []
    tables = file_table_problems((root / rel).parent, code) if code is not None else []
    return out + [Finding(rel, "CV-06", FAIL, f"FS-08 {text}") for text in tables]


def validate(
    root: Path,
    rel: str,
    git: TimeLog,
    scope: Scope | None = None,
    limits: dict[str, Any] | None = None,
    code: Code = None,
) -> list[Finding]:
    text = (root / rel).read_text(encoding="utf-8", errors="replace")
    entry = entry_of(rel, text)
    doc = split_doc(text.splitlines())
    out = front_findings(scope, rel) + link_findings(root, rel, doc) + stale_findings(root, rel, doc, git)
    out += folder_findings(root, rel, entry.lines, limits or CONTEXT_DEFAULTS, code)
    if entry.is_record:
        out.append(Finding(rel, "CV-05", NOTE, f"the kind is {entry.kind}: it tells what happened and is not a rule"))
    return out
