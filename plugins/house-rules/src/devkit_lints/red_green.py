from __future__ import annotations

import argparse
import sys
from collections.abc import Generator

import pluggy
import pytest

from devkit_lints.red_green_record import FAILED, PASSED, REQ_PROPERTY, Recorder, record_path
from devkit_lints.settings import ConfigError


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
        description="Red-then-green record: per test, the last two different results.\n"
        "Use it as a pytest plugin: pytest -p devkit_lints.red_green",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.parse_args(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
