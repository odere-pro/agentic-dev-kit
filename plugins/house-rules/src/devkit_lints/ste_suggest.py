from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from devkit_lints import ste_rules, ste_source

DEFAULT_PROFILE = "design-proposal"
NOUN_THRESHOLD = 3
ALWAYS: dict[str, tuple[int, ...]] = {
    "design-proposal": (1,),
    "adr": (1,),
    "runbook": (6,),
    "incident-report": (6,),
    "api-reference": (3,),
    "commit-message": (4,),
    "pull-request": (4,),
    "ticket": (4,),
    "error-message": (2,),
    "ui-text": (2,),
    "agent-instruction": (8,),
}
SUBJECT_CAP: dict[str, int] = {
    "design-proposal": 2,
    "adr": 2,
    "runbook": 2,
    "incident-report": 2,
    "api-reference": 1,
    "commit-message": 2,
    "pull-request": 2,
    "ticket": 2,
    "error-message": 1,
    "ui-text": 1,
    "agent-instruction": 2,
    "readme": 3,
    "how-to-guide": 3,
    "code-comment": 2,
}
NOUNS: dict[int, tuple[str, ...]] = {
    1: ("component", "service", "contract", "event", "trade-off"),
    2: ("page", "form", "ui", "accessibility"),
    3: ("endpoint", "payload", "database", "schema", "quer(?:y|ies)"),
    4: ("branch(?:es)?", "commit", "pull request", "pipeline", "release"),
    5: ("test", "test double", "coverage", "defect"),
    6: ("environment", "cluster", "metric", "alert", "incident"),
    7: ("authentication", "permission", "secret", "encryption"),
    8: ("model", "prompt", "token", "retrieval", "agent", "tool"),
}
DIR_PROFILES = (
    ("adr", {"adr", "adrs"}),
    ("runbook", {"runbook", "runbooks"}),
    ("how-to-guide", {"how-to", "howto"}),
    ("incident-report", {"incident", "incidents"}),
)
NAME_PROFILES = (
    ("commit-message", re.compile(r"commit_editmsg|ste_commit_msg|commit[-_.]?(msg|message)")),
    ("runbook", re.compile(r"runbook")),
    ("how-to-guide", re.compile(r"how-?to")),
    ("incident-report", re.compile(r"incident")),
    ("pull-request", re.compile(r"pull[-_]?request")),
    ("readme", re.compile(r"^readme$")),
)
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


@dataclass(frozen=True)
class Suggestion:
    profile: str
    vocab: tuple[int, ...]
    excluded: tuple[int, ...]

    def line(self) -> str:
        base = f"--profile {self.profile}"
        return f"{base} --vocab {','.join(str(n) for n in self.vocab)}" if self.vocab else base

    def as_json(self) -> str:
        return json.dumps({"profile": self.profile, "vocab": list(self.vocab), "excluded": list(self.excluded)})


def profile_for(path: Path) -> str:
    name = path.name.lower()
    if path.suffix.lstrip(".").lower() in ste_source.SUPPORTED_SUFFIXES:
        return "code-comment"
    folders = {part.lower() for part in path.parts[:-1]}
    for profile, names in DIR_PROFILES:
        if folders & names:
            return profile
    stem = path.stem.lower() if path.suffix else name
    for profile, pattern in NAME_PROFILES:
        if pattern.search(name if profile == "commit-message" else stem):
            return profile
    return DEFAULT_PROFILE


def _matching_nouns(text: str, number: int) -> tuple[int, int]:
    counts = [len(re.findall(rf"\b(?:{noun})s?\b", text, re.I)) for noun in NOUNS[number]]
    hits = [c for c in counts if c >= NOUN_THRESHOLD]
    return len(hits), sum(hits)


def _ranked(text: str, skip: tuple[int, ...]) -> list[int]:
    scored = [(n, *_matching_nouns(text, n)) for n in NOUNS if n not in skip]
    matching = [(n, nouns, total) for n, nouns, total in scored if nouns]
    return [n for n, _, _ in sorted(matching, key=lambda row: (-row[1], -row[2], row[0]))]


def suggest(path: Path, profile: str | None = None) -> Suggestion:
    chosen = profile or profile_for(path)
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    always = ALWAYS.get(chosen, ())
    room = min(SUBJECT_CAP[chosen], ste_rules.MAX_VOCABULARIES - len(always))
    ranked = _ranked(text, always)
    return Suggestion(chosen, tuple(sorted({*always, *ranked[:room]})), tuple(sorted(ranked[room:])))
