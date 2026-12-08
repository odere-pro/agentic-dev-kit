"""Approve acceptance intent one requirement at a time: make approve APP=<app> [ROLE=tester] [ALL=1].

Or run `python -m devkit_worklog.approve --app <app>`. A person runs it in a terminal.
It shows the Given, When and Then lines of each requirement that has no approval,
and asks: a = approve, n = not approved, s = skip (decide later), q = quit.
--all asks about each requirement; there n clears an approval and s keeps it.
At the end it lists each ID that the person did not approve, so the intent can be changed.
An approval sets approved_by to the role and approved_on to today.
With no terminal (an agent, a pipe, a script), it refuses and changes nothing.
"""

from __future__ import annotations

import argparse
import datetime
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml

import devkit_config
from devkit_worklog.config import Config

EXIT_OK, EXIT_NO_PERSON, EXIT_ERROR = 0, 3, 2
ROLES = ("tester", "owner", "tech lead")
HEADER = "# Acceptance intent per requirement. A person fills approved_by and approved_on; no agent does.\n"
APPROVE, REJECT, SKIP, QUIT = "a", "n", "s", "q"
PROMPT = "[a] approve  [n] not approved  [s] skip  [q] quit > "

Entry = dict[str, Any]


def is_pending(entry: Entry) -> bool:
    return not (str(entry.get("approved_by") or "").strip() and str(entry.get("approved_on") or "").strip())


def current(entry: Entry) -> str:
    if is_pending(entry):
        return "  now: not approved\n"
    return f"  now: approved by {entry['approved_by']} on {entry['approved_on']}\n"


def show(entry: Entry, index: int, total: int) -> str:
    return (
        f"\n[{index}/{total}] {entry['id']}\n"
        f"  Given: {entry.get('given', '')}\n"
        f"  When:  {entry.get('when', '')}\n"
        f"  Then:  {entry.get('then', '')}\n" + current(entry)
    )


def read_key(ask: Callable[[str], str]) -> str:
    while True:
        key = ask(PROMPT).strip().lower()
        if key in (APPROVE, REJECT, SKIP, QUIT):
            return key


def decide(
    entries: list[Entry], ask: Callable[[str], str], role: str, day: str, ask_all: bool = False
) -> tuple[list[Entry], int, list[str]]:
    asked = entries if ask_all else [e for e in entries if is_pending(e)]
    chosen: set[str] = set()
    rejected: list[str] = []
    for index, entry in enumerate(asked, start=1):
        print(show(entry, index, len(asked)))
        key = read_key(ask)
        if key == QUIT:
            break
        if key == APPROVE:
            chosen.add(str(entry["id"]))
        elif key == REJECT:
            rejected.append(str(entry["id"]))
    updated = [
        {**e, "approved_by": role, "approved_on": day}
        if e["id"] in chosen
        else {**e, "approved_by": "", "approved_on": ""}
        if e["id"] in rejected
        else dict(e)
        for e in entries
    ]
    return updated, len(chosen), rejected


def write(path: Path, entries: list[Entry]) -> None:
    body = yaml.safe_dump({"requirements": entries}, sort_keys=False, allow_unicode=True, width=1000)
    path.write_text(HEADER + body, encoding="utf-8")


def parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Approve acceptance intent, one requirement at a time.")
    parser.add_argument("--app", required=True)
    parser.add_argument("--role", default=ROLES[0])
    parser.add_argument("--all", action="store_true", help="ask about each requirement, approved ones too")
    return parser.parse_args(argv)


def main(
    argv: Sequence[str],
    *,
    root: Path,
    is_tty: Callable[[], bool],
    ask: Callable[[str], str],
    today: Callable[[], str],
) -> int:
    args = parse(argv)
    if not is_tty():
        print("approve: refused: a person runs this in a terminal; an agent cannot approve", file=sys.stderr)
        return EXIT_NO_PERSON
    if args.role not in ROLES:
        print(f"approve: role must be one of: {', '.join(ROLES)}", file=sys.stderr)
        return EXIT_ERROR
    path = Config.for_root(root).path("acceptance", args.app)
    if not path.is_file():
        print(f"approve: no file {path.relative_to(root)}", file=sys.stderr)
        return EXIT_ERROR
    try:
        entries = list(yaml.safe_load(path.read_text(encoding="utf-8"))["requirements"])
    except (yaml.YAMLError, KeyError, TypeError) as exc:
        print(f"approve: bad file {path.relative_to(root)} ({type(exc).__name__})", file=sys.stderr)
        return EXIT_ERROR
    if not args.all and not any(is_pending(e) for e in entries):
        print("approve: 0 pending; each requirement is approved. Use --all to review them again")
        return EXIT_OK
    updated, count, rejected = decide(entries, ask, args.role, today(), args.all)
    if updated != entries:
        write(path, updated)
    pending = sum(1 for e in updated if is_pending(e))
    summary = f"approve: {count} approved, {len(rejected)} not approved, {pending} pending."
    print(f"{summary} Next: make acceptance APP={args.app}")
    if rejected:
        print(f"not approved: {', '.join(rejected)}. Say what to change in each intent.")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(
        main(
            sys.argv[1:],
            root=devkit_config.project_root(),
            is_tty=lambda: sys.stdin.isatty() and sys.stdout.isatty(),
            ask=input,
            today=lambda: datetime.date.today().isoformat(),
        )
    )
