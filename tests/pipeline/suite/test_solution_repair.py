"""A bug the test planner confirms goes to the implementer; advent-of-code-check must still pass or it is undone."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from config.settings import settings
from lib.records import Record
from tests.pipeline.fakes import FakeClaude, FakeMutation, FakeSuite, green_summary, red_summary
from tools.answers import Part
from tools.day_files import solution_dir
from tools.pipeline.accounting.spend import Role
from tools.pipeline.headless import NewSession, Resume
from tools.pipeline.ledger import PartOutcome, RunMode, SolvedEarlier
from tools.pipeline.suite import phase
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.turns import SuiteAgents

pytestmark = pytest.mark.functional

DAY = 3
WRITER_STUCK = "STUCK: test_edge expects 0 for an empty row, part1 returns 1"
BUG_TEXT = "part1 counts an empty row as one"
REPAIR = "cause: the empty row is not skipped; fix: skip it in parse"
ORIGINAL = '"""Solve."""\n'
STRAY = "stray.py"
SOLVE = "solve.py"


def confirmed_bug() -> str:
    """The planner's reply confirming a solution bug."""
    prefix = settings().testing.solution_bug_prefix
    return f"{prefix}: {BUG_TEXT}"


def solved_day(days: Path) -> Path:
    """The day's solution folder in the scratch days/, holding one module."""
    folder = solution_dir(DAY)
    folder.mkdir(parents=True)
    (folder / SOLVE).write_text(ORIGINAL)
    assert days in folder.parents
    return folder


def run_repair(fake_claude: FakeClaude, run_check: Callable[[int], bool]) -> SuiteOutcome:
    """The phase with a STUCK writer whose bug the planner confirms; the suite is green after the repair."""
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    agents = SuiteAgents(
        ask=fake_claude,
        run_suite=FakeSuite(queued=[red_summary(), green_summary()]),
        run_mutation=FakeMutation(),
        run_check=run_check,
    )
    return phase.suite_for(DAY, settings().pipeline, outcomes, RunMode.SUBMIT, agents)


class BrokenByTheFix(Record):
    """An advent-of-code-check that finds the implementer's edits (a changed module, a new one) and fails."""

    folder: Path

    def __call__(self, _day: int) -> bool:
        """Leave the implementer's edits behind and fail."""
        (self.folder / SOLVE).write_text('"""Changed."""\n')
        (self.folder / STRAY).write_text('"""Stray."""\n')
        return False


def passing_check(_day: int) -> bool:
    """An advent-of-code-check that still gives the accepted answers."""
    return True


@pytest.mark.usefixtures("scratch_days")
def test_confirmed_bug_is_repaired() -> None:
    """Implementer (fresh session) gets the bug, the check passes, the writer resumes with the repair: green."""
    fake_claude = FakeClaude(replies=["planned", WRITER_STUCK, confirmed_bug(), REPAIR, "tests pass"])
    suite = run_repair(fake_claude, passing_check)
    model = settings().pipeline.impl_model
    (implementer, *implementer_run), (writer, *writer_run) = fake_claude.calls[3:]
    assert suite.status is SuiteStatus.GREEN
    writer_session = Resume(session_id=f"session-{model}")
    assert [implementer_run, writer_run] == [[NewSession(), model], [writer_session, model]]
    assert BUG_TEXT in implementer
    assert REPAIR in writer
    assert Role.IMPLEMENT in {run.role_name for run in suite.spend.runs}


def test_failed_repair_restores_the_solution(scratch_days: Path) -> None:
    """advent-of-code-check failing after the fix: the folder is put back exactly, the day is red and says why."""
    folder = solved_day(scratch_days)
    fake_claude = FakeClaude(replies=["planned", WRITER_STUCK, confirmed_bug(), REPAIR])
    suite = run_repair(fake_claude, BrokenByTheFix(folder=folder))
    assert suite.status is SuiteStatus.RED
    assert ((folder / SOLVE).read_text(), (folder / STRAY).exists()) == (ORIGINAL, False)
    assert any("solution restored" in text and BUG_TEXT in text for text in suite.reason.texts)


def test_implementer_stuck_restores_the_solution(scratch_days: Path) -> None:
    """An implementer that gives up changes nothing that stays, and the check is not trusted with a half fix."""
    folder = solved_day(scratch_days)
    fake_claude = FakeClaude(replies=["planned", WRITER_STUCK, confirmed_bug(), "STUCK: the fix changes the p1 answer"])
    suite = run_repair(fake_claude, passing_check)
    assert suite.status is SuiteStatus.RED
    assert (folder / SOLVE).read_text() == ORIGINAL
    assert len(fake_claude.calls) == len(["test plan", "tests", "replan", "repair"])
