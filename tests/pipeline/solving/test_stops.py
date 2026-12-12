"""What stops a part (a planner STUCK twice or crashed, any package request) and the second opinion that may not."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.solving.script import (
    DAY,
    SolverScript,
    Verification,
    crashed_run,
    quick_pipeline,
    reply,
    solve_part_one,
)
from tools.answers import Part
from tools.pipeline.headless import NewSession
from tools.pipeline.ledger import RunMode, Solved, Stuck
from tools.pipeline.solving.solver import PartSolver
from tools.runner.wire import Crashed

pytestmark = pytest.mark.functional

REASON = "STUCK: nothing confirms what the X means"
SECOND_SESSION = "p2"
SECOND_OPINION_PLANS = (reply(REASON, "p1"), reply("plan written", SECOND_SESSION))


def stuck_part_one() -> Stuck:
    """Solve part 1 of DAY on a submit run and insist it stopped."""
    outcome: Solved | Stuck = PartSolver(DAY, Part.ONE, quick_pipeline(), RunMode.SUBMIT).solve()
    assert isinstance(outcome, Stuck), outcome
    return outcome


def test_stuck_planner_twice_stops_in_round_one(script: SolverScript) -> None:
    """A planner and its fresh second opinion both replying STUCK end the part without an implementer run."""
    script.plans = [reply("STUCK: the puzzle text is missing")]
    outcome = stuck_part_one()
    assert outcome.round_number == 1
    assert settings().pipeline.plan_model in outcome.reason
    assert "the puzzle text is missing" in outcome.reason
    assert len(script.plan_calls) == settings().pipeline.planner_opinions
    assert not script.implement_calls


def test_crashed_planner_stops(script: SolverScript) -> None:
    """A planner run that errored (budget, timeout) is a planner that gave up."""
    script.plans = [crashed_run("Exceeded the max budget")]
    outcome = stuck_part_one()
    assert "couldn't produce a plan: Exceeded the max budget" in outcome.reason
    assert outcome.spend.history == ["round 1: planner gave up: Exceeded the max budget"]


def test_planner_package_request_stops(script: SolverScript) -> None:
    """NEED PACKAGE from the planner becomes the e-mailed package request."""
    pipeline = settings().pipeline
    script.plans = [reply(f"{pipeline.need_package_marker} shapely: polygon clipping")]
    outcome = stuck_part_one()
    assert outcome.reason.startswith(f"{pipeline.package_request_prefix}shapely: polygon clipping")
    assert not script.implement_calls


def test_implementer_package_request_stops(script: SolverScript) -> None:
    """NEED PACKAGE from the implementer stops the part, even though the check passed."""
    pipeline = settings().pipeline
    script.implementations = [reply(f"{pipeline.need_package_marker} shapely: polygon clipping")]
    outcome = stuck_part_one()
    assert outcome.reason.startswith(f"{pipeline.package_request_prefix}shapely: polygon clipping")
    assert not script.submissions
    assert "implementer requests a package" in outcome.spend.history[-1]


def test_missing_import_becomes_a_package_request(script: SolverScript) -> None:
    """A check failing with "No module named" asks for that module, though the implementer asked for nothing."""
    trace = "ModuleNotFoundError: No module named 'shapely.geometry'"
    script.verifications = [Verification(passed=False, real_run=Crashed(error=trace), check_output=trace)]
    outcome = stuck_part_one()
    prefix = settings().pipeline.package_request_prefix
    assert outcome.reason.startswith(f"{prefix}shapely.geometry: solution imports it, not installed")
    assert len(script.plan_calls) == 1


def test_second_opinion_solves_the_part(script: SolverScript) -> None:
    """STUCK, then a plan from a fresh session: the part is solved in round 1."""
    script.plans = list(SECOND_OPINION_PLANS)
    outcome = solve_part_one()
    assert isinstance(outcome, Solved), outcome
    assert outcome.round_number == 1


def test_second_opinion_is_a_fresh_session(script: SolverScript) -> None:
    """The second planner does not resume the first one's session."""
    script.plans = list(SECOND_OPINION_PLANS)
    solve_part_one()
    assert isinstance(script.plan_calls[1][1], NewSession)


def test_second_opinion_hears_the_reason(script: SolverScript) -> None:
    """The second planner's prompt quotes the first one's STUCK reason and names the planning command."""
    script.plans = list(SECOND_OPINION_PLANS)
    solve_part_one()
    second_prompt = script.plan_calls[1][0]
    assert REASON in second_prompt
    assert ".claude/commands/day.md" in second_prompt


def test_second_opinion_is_in_the_history(script: SolverScript) -> None:
    """The first planner's STUCK stays in the part's history."""
    script.plans = list(SECOND_OPINION_PLANS)
    outcome = solve_part_one()
    assert outcome.spend.history[0] == f"round 1: planner gave up: {REASON}"


def test_revisions_resume_the_second_opinion(script: SolverScript) -> None:
    """After a second opinion, the next round's revision resumes the second planner's session."""
    script.plans = list(SECOND_OPINION_PLANS)
    script.implementations = [reply("STUCK: too slow", "i1"), reply("done", "i2")]
    solve_part_one()
    assert script.plan_calls[2][1] == reply("", SECOND_SESSION).session
