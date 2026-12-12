"""pytest plugin (`-p tools.verify.kind_report`): every test has exactly one kind, outcomes are tallied per kind.

The kinds are the markers declared in pyproject.toml ([tool.pytest.ini_options] markers, the same names as
tools.kinds.TestKind; markers that plugins add are not kinds), read from that file. At collection, a test with
no kind marker or with several stops the run with an error that names the test, so a test without a kind cannot
exist. The terminal summary shows a small table of outcomes per
kind; `--kind-summary PATH` also writes them, with the failing node ids, as JSON for advent-of-code-test
(tools.suite_reports.KindRun).

The plugin imports nothing from the project: it is loaded before coverage and beartype start, and anything it
imported would escape both.
"""

from __future__ import annotations

import json
import tomllib
from collections import Counter
from enum import StrEnum
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, Field

type Tallies = dict[str, dict[str, int]]


class TestOutcome(StrEnum):
    """A test's final outcome, named like the tools.kinds.KindTally keys."""

    __test__ = False

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


def registered_kinds(config: pytest.Config) -> tuple[str, ...]:
    """The markers pyproject.toml declares ([tool.pytest.ini_options] markers), in order; plugins' markers excluded."""
    if not config.inipath or config.inipath.name != "pyproject.toml":
        raise pytest.UsageError(
            f"test kinds are the markers declared in pyproject.toml, but pytest read {config.inipath}"
        )
    pyproject = tomllib.loads(config.inipath.read_text())
    lines: list[str] = pyproject["tool"]["pytest"]["ini_options"]["markers"]
    return tuple(line.partition(":")[0].strip() for line in lines)


def kinds_of(test: pytest.Item, known: tuple[str, ...]) -> list[str]:
    """The distinct kind markers on a test, from its module, class, function or parameter set."""
    return sorted({marker.name for marker in test.iter_markers() if marker.name in known})


def kind_problem(nodeid: str, kinds: list[str]) -> str:
    """Why a test's kind markers are wrong: the ones it has (none, or more than one)."""
    found = ", ".join(kinds) or "none"
    return f"{nodeid}: found {found}"


def tally_row(kind: str, counts: tuple[int, ...]) -> str:
    """One row of the terminal table, each count under its outcome's header."""
    columns = zip(counts, TestOutcome, strict=True)
    cells = (str(count).rjust(len(outcome)) for count, outcome in columns)
    return " ".join((kind, *cells))


def phase_outcome(report: pytest.TestReport) -> tuple[TestOutcome, ...]:
    """What one phase report decides, if anything: a failure or a skip in any phase, a pass only in the call."""
    if report.failed:
        return (TestOutcome.FAILED,)
    if report.skipped:
        return (TestOutcome.SKIPPED,)
    return (TestOutcome.PASSED,) if report.when == "call" else ()


class KindReport(BaseModel):
    """The plugin's state: each test's kind and outcome, collected over the session (hashable, as pluggy needs)."""

    model_config = ConfigDict(extra="forbid", strict=True, validate_assignment=True)
    __eq__ = object.__eq__
    __hash__ = object.__hash__

    summary_paths: tuple[str, ...]
    known: tuple[str, ...]
    kind_by_test: dict[str, str] = Field(default_factory=dict)
    outcome_by_test: dict[str, TestOutcome] = Field(default_factory=dict)

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        """Refuse tests without exactly one kind; remember each test's kind."""
        kinds = {test.nodeid: kinds_of(test, self.known) for test in session.items}
        wrong = {nodeid: found for nodeid, found in kinds.items() if len(found) != 1}
        problems = [kind_problem(nodeid, found) for nodeid, found in wrong.items()]
        if problems:
            heading = f"each test needs exactly one kind marker ({', '.join(self.known)}):"
            raise pytest.UsageError("\n".join([heading, *problems]))
        self.kind_by_test = {nodeid: found[0] for nodeid, found in kinds.items()}

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """Fold each setup / call / teardown report into the test's outcome: the first decision, unless one fails."""
        for outcome in phase_outcome(report):
            if outcome is TestOutcome.FAILED or report.nodeid not in self.outcome_by_test:
                self.outcome_by_test[report.nodeid] = outcome

    def kind_outcomes(self) -> list[tuple[str, str]]:
        """(kind, outcome) of every test that ran."""
        outcomes = self.outcome_by_test.items()
        return [(self.kind_by_test[test], outcome) for test, outcome in outcomes]

    def tallies(self) -> Tallies:
        """Outcome counts per kind ({"passed", "failed", "skipped"}), in declared order, for the kinds that ran."""
        counted = Counter(self.kind_outcomes())
        return {
            kind: {outcome.value: counted[kind, outcome] for outcome in TestOutcome}
            for kind in self.known
            if any(counted[kind, outcome] for outcome in TestOutcome)
        }

    def failures(self) -> list[str]:
        """Node ids of the failed tests, in run order."""
        return [test for test, outcome in self.outcome_by_test.items() if outcome == TestOutcome.FAILED]

    def pytest_terminal_summary(self, terminalreporter: pytest.TerminalReporter) -> None:
        """A compact table: one row per kind that ran."""
        tallies = self.tallies()
        width = max(map(len, tallies), default=0)
        if tallies:
            terminalreporter.write_line(" ".join(("kind".ljust(width), *TestOutcome)))
        for kind, tally in tallies.items():
            counts = tuple(tally[outcome] for outcome in TestOutcome)
            terminalreporter.write_line(tally_row(kind.ljust(width), counts))

    def pytest_sessionfinish(self) -> None:
        """Write the JSON summary to every --kind-summary path given."""
        kind_run = {"kinds": self.tallies(), "failures": self.failures()}
        for summary_path in self.summary_paths:
            Path(summary_path).write_text(f"{json.dumps(kind_run, indent=2)}\n")


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register --kind-summary."""
    parser.addoption(
        "--kind-summary",
        action="append",
        default=[],
        help="write outcome counts per test kind as JSON to this path (repeatable)",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register the stateful part of the plugin for this session."""
    summary_paths = tuple(map(str, config.getoption("--kind-summary")))
    report = KindReport(summary_paths=summary_paths, known=registered_kinds(config))
    config.pluginmanager.register(report, KindReport.__name__)
