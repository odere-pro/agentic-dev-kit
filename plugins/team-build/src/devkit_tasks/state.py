from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from devkit_tasks.fingerprint import Fingerprint


class StateError(ValueError):
    pass


@dataclass(frozen=True)
class Check:
    passed: bool
    row: str
    codes: tuple[int, ...]


@dataclass(frozen=True)
class State:
    fingerprint: Fingerprint | None
    rounds: Mapping[str, int]
    checks: Mapping[str, Check]

    def with_fingerprint(self, fingerprint: Fingerprint) -> State:
        return replace(self, fingerprint=fingerprint)

    def with_check(self, task_id: str, check: Check) -> State:
        others = {k: v for k, v in self.rounds.items() if k != task_id}
        rounds = others if check.passed else {**others, task_id: self.rounds.get(task_id, 0) + 1}
        return replace(self, rounds=rounds, checks={**self.checks, task_id: check})

    def to_data(self) -> dict[str, object]:
        return {
            "fingerprint": None if self.fingerprint is None else self.fingerprint.to_data(),
            "rounds": dict(self.rounds),
            "checks": {k: {"passed": c.passed, "row": c.row, "codes": list(c.codes)} for k, c in self.checks.items()},
        }


def _check(data: object) -> Check:
    if not isinstance(data, dict):
        raise ValueError("a check is not an object")
    passed, row, codes = data.get("passed"), data.get("row"), data.get("codes")
    if not (isinstance(passed, bool) and isinstance(row, str) and isinstance(codes, list)):
        raise ValueError("a check has a bad passed, row or codes field")
    if not all(isinstance(c, int) for c in codes):
        raise ValueError("a check has a code that is not a number")
    return Check(passed=passed, row=row, codes=tuple(codes))


def _mapping(data: object, name: str) -> dict[str, object]:
    if not isinstance(data, dict):
        raise ValueError(f"{name} is not an object")
    return data


def _from_data(data: object) -> State:
    top = _mapping(data, "state")
    rounds = _mapping(top.get("rounds", {}), "rounds")
    if not all(isinstance(v, int) for v in rounds.values()):
        raise ValueError("a round count is not a number")
    raw = top.get("fingerprint")
    return State(
        fingerprint=None if raw is None else Fingerprint.from_data(raw),
        rounds={k: int(v) for k, v in rounds.items()},  # type: ignore[call-overload]
        checks={k: _check(v) for k, v in _mapping(top.get("checks", {}), "checks").items()},
    )


def load(path: Path) -> State:
    if not path.is_file():
        return State(None, {}, {})
    try:
        return _from_data(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        raise StateError(f"state file {path} is bad: {exc}") from exc


def save(path: Path, state: State) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state.to_data(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
