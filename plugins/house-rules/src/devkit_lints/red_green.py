"""Red-then-green record: a pytest plugin that keeps, per test, the last two different results.

Load it with `pytest -p devkit_lints.red_green`. The file is `[evidence] red_green` of `devkit.toml`
(default `out/red-green.jsonl`). It holds test ids, requirement IDs, results and UTC time stamps.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Generator, Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import pluggy
import pytest

from devkit_lints.settings import EVIDENCE_DEFAULTS, ConfigError, typed_table

PASSED = "passed"
FAILED = "failed"
REQ_PROPERTY = "req"

Clock = Callable[[], datetime]


@dataclass(frozen=True)
class Record:
    test: str
    req: str
    before: str | None
    before_at: str | None
    after: str
    after_at: str


def record_path(root: Path) -> Path:
    return root / str(typed_table(root, "evidence", EVIDENCE_DEFAULTS)["red_green"])


def utc_now() -> datetime:
    return datetime.now(UTC)


def reading(record: Record | None) -> str:
    if record is None or record.after == FAILED:
        return "no green run" if record else "no red run"
    return "red then green" if record.before == FAILED else "no red run"


def update(old: Record | None, test: str, req: str, result: str, stamp: str) -> Record:
    if old is None:
        return Record(test, req, None, None, result, stamp)
    if old.after == result:
        return Record(test, req or old.req, old.before, old.before_at, result, stamp)
    return Record(test, req or old.req, old.after, old.after_at, result, stamp)


def load(path: Path) -> dict[str, Record]:
    if not path.exists():
        return {}
    rows = (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    return {row["test"]: Record(**row) for row in rows}


def save(path: Path, records: Iterable[Record]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(asdict(r), sort_keys=True) for r in sorted(records, key=lambda r: r.test)]
    path.write_text("\n".join(lines) + "\n" if lines else "")


class Recorder:
    def __init__(self, path: Path, clock: Clock = utc_now) -> None:
        self.path = path
        self.clock = clock
        self.results: dict[str, tuple[str, str]] = {}

    def observe(self, test: str, req: str, result: str) -> None:
        previous = self.results.get(test)
        if previous is None or previous[1] != FAILED:
            self.results[test] = (req, result)

    def write(self) -> None:
        stamp = self.clock().isoformat(timespec="seconds")
        records = load(self.path)
        for test, (req, result) in self.results.items():
            records[test] = update(records.get(test), test, req, result, stamp)
        save(self.path, records.values())


def result_of(report: pytest.TestReport) -> str | None:
    if report.failed:
        return FAILED
    if report.when == "call" and report.passed:
        return PASSED
    return None


class RedGreenPlugin:
    def __init__(self, recorder: Recorder) -> None:
        self.recorder = recorder

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item: pytest.Item) -> Generator[None, pluggy.Result[pytest.TestReport], None]:
        outcome = yield
        req = next((str(m.args[0]) for m in item.iter_markers("req") if m.args), "")
        outcome.get_result().user_properties.append((REQ_PROPERTY, req))

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        result = result_of(report)
        if result is None:
            return
        req = dict(report.user_properties).get(REQ_PROPERTY, "")
        self.recorder.observe(report.nodeid, str(req), result)

    def pytest_sessionfinish(self, session: pytest.Session) -> None:
        if not hasattr(session.config, "workerinput"):
            self.recorder.write()


def pytest_configure(config: pytest.Config) -> None:
    try:
        path = record_path(config.rootpath)
    except ConfigError as exc:
        raise pytest.UsageError(str(exc)) from None
    config.pluginmanager.register(RedGreenPlugin(Recorder(path)), "red-green-record")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__ + "\nThis module is a pytest plugin: pytest -p devkit_lints.red_green"
    )
    parser.parse_args(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
