"""`advent-of-code-mutation-test DAY`: prints the day's mutation line and exits 1 below the floor."""

from __future__ import annotations

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tests.pipeline.fakes import strong_mutation, weak_mutation
from tools.pipeline.suite.mutation import MutationReport, main

pytestmark = pytest.mark.functional

DAY = 6


class MutateExitedError(Exception):
    """Raised by the stand-in for exit_with, carrying the status."""


def mutate_exit(status: int) -> None:
    """Stands in for exit_with without ending the test process."""
    raise MutateExitedError(status)


class PlannedMutation(MutableRecord):
    """Stands in for mutate_day: returns `report` and records the days asked for."""

    report: MutationReport
    asked: list[int] = Field(default_factory=list)

    def __call__(self, day: int) -> MutationReport:
        """The planned report."""
        self.asked.append(day)
        return self.report


def run_cli(monkeypatch: pytest.MonkeyPatch, planned: PlannedMutation) -> None:
    """advent-of-code-mutation-test DAY with mutate_day and exit_with replaced."""
    monkeypatch.setattr("tools.pipeline.suite.mutation.mutate_day", planned)
    monkeypatch.setattr("tools.pipeline.suite.mutation.exit_with", mutate_exit)
    monkeypatch.setattr("sys.argv", ["advent-of-code-mutation-test", str(DAY)])
    main()


@pytest.mark.parametrize(("report", "status"), [(strong_mutation(), "0"), (weak_mutation(), "1")])
def test_cli_prints_line_and_exits_by_strength(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], report: MutationReport, status: str
) -> None:
    """The day's one line goes to stdout; exit 0 when strong, 1 when weak."""
    planned = PlannedMutation(report=report)
    with pytest.raises(MutateExitedError, match=status):
        run_cli(monkeypatch, planned)
    assert planned.asked == [DAY]
    assert capsys.readouterr().out == f"{report.line(DAY)}\n"
