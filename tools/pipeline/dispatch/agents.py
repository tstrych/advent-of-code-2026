"""Who works on a day in the unattended run: the part solver and the collaborators of the test and review phases.

run_day / solve_day take one DayAgents; the defaults are the real ones, tests pass fakes.
"""

from __future__ import annotations

from collections.abc import Callable

from pydantic import Field

from config.sections.automation import PipelineSettings
from lib.records import Record
from tools.answers import Part
from tools.pipeline import ledger
from tools.pipeline.review.phase import ReviewAgents
from tools.pipeline.solving.solver import PartSolver
from tools.pipeline.suite.turns import SuiteAgents

type SolvePart = Callable[[int, Part, PipelineSettings, ledger.RunMode], ledger.Solved | ledger.Stuck]


def solve_part(day: int, part: Part, pipeline: PipelineSettings, mode: ledger.RunMode) -> ledger.Solved | ledger.Stuck:
    """Plan → implement → verify → submit rounds for one part (tools.pipeline.solving.solver.PartSolver)."""
    return PartSolver(day, part, pipeline, mode).solve()


class DayAgents(Record):
    """What a day's run calls out to: the part solver, the test phase's and the review loop's agents."""

    solve_part: SolvePart = solve_part
    suite: SuiteAgents = Field(default_factory=SuiteAgents)
    review: ReviewAgents = Field(default_factory=ReviewAgents)
