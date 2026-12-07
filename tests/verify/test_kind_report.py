"""The kind plugin and advent-of-code-test's day verdict: outcome folding, tallies, coverage, the summary line."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import pytest
from pydantic import ValidationError

from config.settings import settings
from tools.kinds import KindTally, SuiteSummary, TestKind, red_reasons, summary_line
from tools.process import Completed, run_in_root
from tools.runtime import python_executable
from tools.suite_reports import total_coverage
from tools.verify import testing
from tools.verify.kind_report import KindReport, TestOutcome, registered_kinds

type Phase = Literal["setup", "call", "teardown"]
type PhaseOutcome = Literal["passed", "failed", "skipped"]

PASSED_PHASE: PhaseOutcome = "passed"
FAILED_PHASE: PhaseOutcome = "failed"
SKIPPED_PHASE: PhaseOutcome = "skipped"
NODE = "x.py::t"

UNIT = TestKind.UNIT.value
PASSING = KindTally(passed=3, failed=0, skipped=0)
MIXED = KindTally(passed=2, failed=1, skipped=1)
LOW_COVERAGE = 71.4
SOLVE_COVERAGE = 90
MARKED_TESTS = """import pytest

pytestmark = pytest.mark.unit


def test_passes() -> None:
    assert True


def test_fails() -> None:
    assert False
"""
UNMARKED_TEST = "def test_without_kind() -> None:\n    assert True\n"
TWICE_MARKED_TEST = """import pytest

pytestmark = pytest.mark.unit


@pytest.mark.smoke
def test_with_two_kinds() -> None:
    assert True
"""


def coverage_report() -> dict[str, object]:
    """A coverage.py JSON report: the totals advent-of-code-test reads, plus per-file detail it ignores."""
    files = {"days/day05/solution/solve.py": {"summary": {"covered_lines": 9, "num_statements": 10}}}
    return {"totals": {"percent_covered": SOLVE_COVERAGE, "covered_lines": 9}, "files": files}


def phase(when: Phase, outcome: PhaseOutcome) -> pytest.TestReport:
    """A report of one test phase."""
    return pytest.TestReport(NODE, ("x.py", 0, "t"), {}, outcome, "", when)


def all_kinds_passing() -> SuiteSummary:
    """A day whose every required kind passed (three tests each), fully covered."""
    tallies = dict.fromkeys(settings().testing.required_day_kinds, PASSING)
    return SuiteSummary(green=True, kinds=tallies, coverage=100, failures=[])


def run_plugin(folder: Path, *extra: str) -> Completed:
    """Run pytest with the kind plugin on one folder, in file order."""
    plugin = settings().testing.report_plugin
    command = [python_executable(), "-m", "pytest", "-p", plugin, "-q", "-p", "no:randomly"]
    command.extend((*extra, str(folder)))
    return run_in_root(command)


@pytest.mark.unit
class TestOutcomes:
    """Folding setup / call / teardown into one outcome, and tallying per kind."""

    @pytest.mark.parametrize(
        ("phases", "folded"),
        [
            ((("setup", PASSED_PHASE),), {}),
            ((("setup", PASSED_PHASE), ("call", PASSED_PHASE)), {NODE: TestOutcome.PASSED}),
            ((("setup", SKIPPED_PHASE), ("teardown", PASSED_PHASE)), {NODE: TestOutcome.SKIPPED}),
            ((("call", PASSED_PHASE), ("teardown", FAILED_PHASE)), {NODE: TestOutcome.FAILED}),
            ((("setup", FAILED_PHASE), ("teardown", PASSED_PHASE)), {NODE: TestOutcome.FAILED}),
            ((("call", SKIPPED_PHASE), ("teardown", PASSED_PHASE)), {NODE: TestOutcome.SKIPPED}),
        ],
    )
    def test_phases_fold_into_one_outcome(
        self,
        phases: tuple[tuple[Phase, PhaseOutcome], ...],
        folded: dict[str, TestOutcome],
    ) -> None:
        """Any failing phase wins, else the first skip or passing call; a passing setup alone decides nothing."""
        report = KindReport(summary_paths=(), known=tuple(TestKind))
        for when, outcome in phases:
            report.pytest_runtest_logreport(phase(when, outcome))
        assert report.outcome_by_test == folded

    def test_registered_markers_are_the_kinds(self, pytestconfig: pytest.Config) -> None:
        """pyproject.toml registers exactly the TestKind names, in order: the plugin's vocabulary."""
        assert registered_kinds(pytestconfig) == tuple(TestKind)

    def test_tallies_and_failures(self) -> None:
        """Counts per kind in TestKind order, kinds that never ran left out, failures in run order."""
        report = KindReport(summary_paths=(), known=tuple(TestKind))
        report.kind_by_test = {"a": TestKind.SMOKE, "b": UNIT, "c": UNIT, "d": UNIT}
        report.outcome_by_test = {
            "b": TestOutcome.FAILED,
            "a": TestOutcome.PASSED,
            "c": TestOutcome.PASSED,
            "d": TestOutcome.SKIPPED,
        }
        assert report.tallies() == {
            UNIT: KindTally(passed=1, failed=1, skipped=1),
            TestKind.SMOKE: KindTally(passed=1, failed=0, skipped=0),
        }
        assert report.failures() == ["b"]


@pytest.mark.unit
class TestDayVerdict:
    """advent-of-code-test N: reasons for red and the one-line summary."""

    def test_green_day_has_no_reasons(self) -> None:
        """All kinds, full coverage, no failures: green."""
        summary = all_kinds_passing()
        assert not red_reasons(summary)
        line = summary_line(2, summary, [])
        assert line.startswith("day02 tests GREEN | smoke 3 · unit 3")
        assert line.endswith("| coverage 100%")

    def test_red_reasons(self) -> None:
        """Missing kinds, low coverage and failures (capped) are all named."""
        many = [f"t{index}" for index in range(settings().testing.max_listed_failures + 2)]
        summary = SuiteSummary(green=False, kinds={UNIT: MIXED}, coverage=LOW_COVERAGE, failures=many)
        reasons = red_reasons(summary)
        assert reasons[0].startswith("missing smoke, functional")
        floor = settings().testing.day_coverage_floor
        assert reasons[1] == f"coverage 71% < {floor:g}%"
        assert reasons[2].endswith("(+2 more)")
        line = summary_line(2, summary, reasons)
        assert line.startswith("day02 tests RED | unit 2/4 | coverage 71% | missing smoke")

    def test_pytest_problem(self) -> None:
        """Passing and failing runs are not broken (failures are listed by id); other exits are named."""
        assert not testing.PytestExit.is_broken(pytest.ExitCode.TESTS_FAILED)
        assert testing.PytestExit.is_broken(pytest.ExitCode.USAGE_ERROR)
        assert testing.PytestExit.problem(pytest.ExitCode.USAGE_ERROR) == "pytest usage error"
        assert testing.PytestExit.problem(-1) == "pytest exit -1"

    def test_coverage_is_the_reports_total(self, project_scratch: Path) -> None:
        """coverage.py's total (explore.py, tests omitted by pyproject); no report is 0%; no totals is refused."""
        report_path = project_scratch / settings().testing.coverage_file
        assert not total_coverage(report_path)
        report_path.write_text(json.dumps(coverage_report()))
        assert total_coverage(report_path) == pytest.approx(SOLVE_COVERAGE)
        report_path.write_text(json.dumps({"files": {}}))
        with pytest.raises(ValidationError, match="totals"):
            total_coverage(report_path)


@pytest.mark.functional
class TestPluginRun:
    """The plugin inside a real pytest run on throwaway test files."""

    def test_tallies_are_printed_and_written(self, project_scratch: Path) -> None:
        """The table shows the kind; --kind-summary holds the tallies and the failing id."""
        (project_scratch / "test_marked.py").write_text(MARKED_TESTS)
        summary_path = project_scratch / settings().testing.kind_summary_file
        completed = run_plugin(project_scratch, f"--kind-summary={summary_path}")
        assert completed.status == pytest.ExitCode.TESTS_FAILED
        rows = [line.split() for line in completed.stdout.splitlines()]
        assert ["kind", *TestOutcome] in rows
        assert [UNIT, "1", "1", "0"] in rows
        written = json.loads(summary_path.read_text())
        assert written["kinds"] == {UNIT: KindTally(passed=1, failed=1, skipped=0)}
        assert [failure.rsplit("::", 1)[1] for failure in written["failures"]] == ["test_fails"]

    @pytest.mark.parametrize(
        ("source", "offender"),
        [
            (UNMARKED_TEST, "test_without_kind: found none"),
            (TWICE_MARKED_TEST, "test_with_two_kinds: found smoke, unit"),
        ],
    )
    def test_wrong_kind_count_stops_the_run(self, project_scratch: Path, source: str, offender: str) -> None:
        """Zero or several kinds is a usage error naming the test and what it has."""
        (project_scratch / "test_offender.py").write_text(source)
        completed = run_plugin(project_scratch)
        assert completed.status == pytest.ExitCode.USAGE_ERROR
        assert f"test_offender.py::{offender}" in completed.stderr
