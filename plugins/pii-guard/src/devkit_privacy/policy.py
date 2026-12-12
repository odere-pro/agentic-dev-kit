"""One PII policy for the hooks and the repo scan: what counts and where it is allowed.

Counts by default: valid personnummer, email, phone, IBAN, payment card and labelled account numbers.
`[privacy] kinds` picks other kinds. Names and long ids are too noisy outside a model call.
Allowed: folder pairs from `[privacy] allowed_dirs` (default `data/synthetic`, `tests/fixtures`), project paths
that match a glob in `[privacy] allowed_paths` (`*` also matches `/`), text
with the marker in its first 3 lines, and exact strings in the allowlist file. Values never leave.
"""

from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

import devkit_config
from devkit_privacy.mask import find_pii

KINDS = ("pnr", "email", "phone", "iban", "card", "account")
ALL_KINDS = frozenset({*KINDS, "id", "address", "name"})
MARKER = "pii-scan: synthetic"
MAX_FILE_BYTES = 2_000_000
DEFAULTS: dict[str, object] = {
    "allowed_dirs": [["data", "synthetic"], ["tests", "fixtures"]],
    "allowlist": ".pii-allowlist",
    "kinds": list(KINDS),
    "allowed_paths": [],
}


def _globs(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(p, str) for p in value):
        raise ValueError("devkit.toml: [privacy] allowed_paths must be a list of glob patterns")
    return tuple(value)


def _kinds(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not value or not ALL_KINDS.issuperset(value):
        raise ValueError(f"devkit.toml: [privacy] kinds must be a list from {sorted(ALL_KINDS)}")
    return tuple(str(k) for k in value)


@dataclass(frozen=True)
class Policy:
    allowed_dirs: tuple[tuple[str, str], ...]
    allow_words: tuple[str, ...]
    root: Path | None = None
    kinds: tuple[str, ...] = KINDS
    allowed_globs: tuple[str, ...] = ()

    @classmethod
    def for_root(cls, root: Path) -> Policy:
        cfg = devkit_config.table(root, "privacy", DEFAULTS)
        pairs = tuple((str(a), str(b)) for a, b in cfg["allowed_dirs"])
        allow_file = root / str(cfg["allowlist"])
        words = (
            tuple(w for w in allow_file.read_text(encoding="utf-8").splitlines() if w and not w.startswith("#"))
            if allow_file.is_file()
            else ()
        )
        return cls(
            allowed_dirs=pairs,
            allow_words=words,
            root=root.resolve(),
            kinds=_kinds(cfg["kinds"]),
            allowed_globs=_globs(cfg["allowed_paths"]),
        )

    def allowed_path(self, path: Path) -> bool:
        """True in an allowed folder pair or on an allowed glob. Under the root, only the part below the root counts."""
        if self.root and path.is_absolute() and path.resolve().is_relative_to(self.root):
            path = path.resolve().relative_to(self.root)
        if any(fnmatchcase(path.as_posix(), glob) for glob in self.allowed_globs):
            return True
        parts = path.parts
        return any(parts[i : i + 2] == pair for pair in self.allowed_dirs for i in range(len(parts) - 1))

    def kinds_in(self, text: str) -> list[str]:
        """PII kinds in ``text`` after removing allowlisted strings. Never returns values."""
        if MARKER in "\n".join(text.splitlines()[:3]):
            return []
        for word in self.allow_words:
            text = text.replace(word, " ")
        return sorted(k for k in find_pii(text) if k in self.kinds)

    def kinds_in_file(self, path: Path) -> list[str]:
        if self.allowed_path(path) or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return []
        try:
            return self.kinds_in(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            return []
