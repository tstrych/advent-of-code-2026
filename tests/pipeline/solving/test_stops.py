"""What stops a part at once: a planner that gives up and any package request (planner, implementer or import)."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.solving.script import DAY, SolverScript, Verification, crashed_run, quick_pipeline, reply
from tools.answers import Part
from tools.pipeline.ledger import RunMode, Solved, Stuck
from tools.pipeline.solving.solver import PartSolver
from tools.runner.wire import Crashed

pytestmark = pytest.mark.functional


def stuck_part_one() -> Stuck:
    """Solve part 1 of DAY on a submit run and insist it stopped."""
    outcome: Solved | Stuck = PartSolver(DAY, Part.ONE, quick_pipeline(), RunMode.SUBMIT).solve()
    assert isinstance(outcome, Stuck), outcome
    return outcome


def test_stuck_planner_stops_in_round_one(script: SolverScript) -> None:
    """A planner replying STUCK ends the part without an implementer run, naming the planner model."""
    script.plans = [reply("STUCK: the puzzle text is missing")]
    outcome = stuck_part_one()
    assert outcome.round_number == 1
    assert settings().pipeline.plan_model in outcome.reason
    assert "the puzzle text is missing" in outcome.reason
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
    script.verifications = [Verification(passed=False, real_run=Crashed(trace), check_output=trace)]
    outcome = stuck_part_one()
    prefix = settings().pipeline.package_request_prefix
    assert outcome.reason.startswith(f"{prefix}shapely.geometry: solution imports it, not installed")
    assert len(script.plan_calls) == 1
