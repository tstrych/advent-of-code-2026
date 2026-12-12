"""A test writer's STUCK goes to the test planner, who corrects the plan, explains it or upholds the STUCK."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.fakes import FakeClaude, FakeSuite, green_summary, red_summary
from tests.pipeline.suite.test_suite_phase import run_phase
from tools.pipeline.accounting.spend import Role
from tools.pipeline.headless import NewSession, Resume
from tools.pipeline.suite import phase
from tools.pipeline.suite.outcome import SuiteStatus, suite_section_lines
from tools.pipeline.suite.turns import WriterTurns

pytestmark = pytest.mark.functional

FALSE_PROPERTY = "STUCK: property 5 is false, 'bgb' has period 2 and 'bgbbgb' period 3"
REVISED = "REVISED: property 5 now bounds the period instead of claiming equality"
UNDECIDABLE = "STUCK: the puzzle text does not say what an empty barcode prints"


def test_corrected_plan_lets_the_writer_finish() -> None:
    """STUCK → Opus in a fresh session with the writer's reason → Sonnet resumes with Opus's reply → green."""
    fake_claude = FakeClaude(replies=["planned", FALSE_PROPERTY, REVISED, "tests fixed"])
    suite = run_phase(fake_claude, FakeSuite(queued=[red_summary(), green_summary()]))
    pipeline = settings().pipeline
    replan, resumed = fake_claude.calls[2:]
    planner_turn = (NewSession(), pipeline.plan_model)
    assert (suite.status, replan[1:]) == (SuiteStatus.GREEN, planner_turn)
    assert FALSE_PROPERTY in replan[0]
    assert resumed[1:] == (Resume(session_id=f"session-{pipeline.impl_model}"), pipeline.impl_model)
    assert REVISED in resumed[0]
    assert (suite.fix_rounds, suite.replans) == (0, 1)


def test_upheld_stuck_ends_red() -> None:
    """Opus upholding the STUCK for a reason no agent can fix stops the phase: red, reason quoted."""
    fake_claude = FakeClaude(replies=["planned", FALSE_PROPERTY, UNDECIDABLE])
    suite = run_phase(fake_claude, FakeSuite(queued=[red_summary()]))
    assert suite.status is SuiteStatus.RED
    assert len(fake_claude.calls) == len(["test plan", "tests", "replan"])
    assert any(UNDECIDABLE in text for text in suite.reason.texts)
    assert "writer STUCK sent to the test planner 1x" in suite_section_lines(suite)[0]


def test_replans_are_capped() -> None:
    """A writer still STUCK after the planner's turns ends red as a writer that gave up."""
    replan_rounds = settings().testing.replan_rounds
    stuck_again = [reply for _ in range(replan_rounds) for reply in (FALSE_PROPERTY, REVISED)]
    fake_claude = FakeClaude(replies=["planned", *stuck_again, FALSE_PROPERTY])
    suite = run_phase(fake_claude, FakeSuite(queued=[red_summary()]))
    planner_turns = [run for run in suite.spend.runs if run.role_name == Role.TEST_PLAN]
    assert suite.status is SuiteStatus.RED
    assert len(planner_turns) == 1 + replan_rounds
    assert any("the test writer gave up" in text for text in suite.reason.texts)


def test_turn_counts() -> None:
    """A STUCK reply uses a replan, any other reply a fix round; the round number counts both."""
    stuck = FakeClaude(replies=[FALSE_PROPERTY])("x", NewSession(), "m", settings().pipeline)
    done = FakeClaude()("x", NewSession(), "m", settings().pipeline)
    turns = WriterTurns().after(stuck).after(done)
    assert (turns.fix_round, turns.replans, turns.round_number) == (1, 1, 3)
    assert not turns.another(green_summary(), done)


def test_stages_are_logged_and_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """The journal names the STUCK hand-off and the planner's verdict; the e-mail heading counts the hand-off."""
    journal: list[str] = []
    monkeypatch.setattr(phase, "log", journal.append)
    fake_claude = FakeClaude(replies=["planned", FALSE_PROPERTY, f"{REVISED}\ndetails", "tests fixed"])
    suite = run_phase(fake_claude, FakeSuite(queued=[red_summary(), green_summary()]))
    assert any(line.endswith("writer STUCK, the test planner checks the plan") for line in journal)
    assert any(line.endswith(f"planner verdict: {REVISED}") for line in journal)
    assert "writer STUCK sent to the test planner 1x" in suite_section_lines(suite)[0]
