"""The per-day test phase: test plan → tests → advent-of-code-test → fix rounds, all faked."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.fakes import FakeClaude, FakeMutation, FakeSuite, green_summary, red_summary
from tools.answers import Part
from tools.pipeline.accounting.spend import Role, Spend
from tools.pipeline.headless import Resume
from tools.pipeline.ledger import NotMeasured, PartOutcome, RunMode, SolvedEarlier, Stuck
from tools.pipeline.suite import phase
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus
from tools.pipeline.suite.turns import SuiteAgents

pytestmark = pytest.mark.functional

DAY = 3


def run_phase(fake_claude: FakeClaude, fake_suite: FakeSuite, mode: RunMode = RunMode.SUBMIT) -> SuiteOutcome:
    """The phase for a day whose two parts are solved."""
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    agents = SuiteAgents(ask=fake_claude, run_suite=fake_suite, run_mutation=FakeMutation())
    return phase.suite_for(DAY, settings().pipeline, outcomes, mode, agents)


def test_green_first_try_needs_no_fix_round() -> None:
    """Opus plans, Sonnet writes, advent-of-code-test is green: two Claude runs, one advent-of-code-test run."""
    fake_claude, fake_suite = FakeClaude(), FakeSuite(queued=[green_summary()])
    suite = run_phase(fake_claude, fake_suite)
    pipeline = settings().pipeline
    assert suite.status is SuiteStatus.GREEN
    assert [call[0] for call in fake_claude.calls] == [f"/testplan {DAY}", f"/tests {DAY}"]
    assert [call[2] for call in fake_claude.calls] == [pipeline.plan_model, pipeline.impl_model]
    assert fake_suite.runs == 1
    assert suite.fix_rounds == 0


def test_fix_round_resumes_the_writer_session() -> None:
    """The fix turn resumes the test writer's session and quotes the failures and missing kinds."""
    fake_claude, fake_suite = FakeClaude(), FakeSuite(queued=[red_summary(), green_summary()])
    suite = run_phase(fake_claude, fake_suite)
    fix_prompt, fix_session, _model = fake_claude.calls[-1]
    assert suite.status is SuiteStatus.GREEN
    assert suite.fix_rounds == 1
    writer_model = settings().pipeline.impl_model
    assert fix_session == Resume(session_id=f"session-{writer_model}")
    assert "test_unit.py::test_parse" in fix_prompt
    assert settings().testing.required_day_kinds[0] in fix_prompt


def test_red_after_every_fix_round_is_red() -> None:
    """Out of fix rounds the suite stays red, with every run recorded under the test roles."""
    fake_claude, fake_suite = FakeClaude(), FakeSuite(queued=[red_summary()])
    suite = run_phase(fake_claude, fake_suite)
    fix_rounds = settings().testing.fix_rounds
    assert suite.status is SuiteStatus.RED
    assert suite.fix_rounds == fix_rounds
    assert fake_suite.runs == fix_rounds + 1
    assert {run.role_name for run in suite.spend.runs} == {Role.TEST_PLAN, Role.TEST_IMPLEMENT}
    assert {run.stage for run in suite.spend.runs} == {"Tests"}


def test_dry_run_skips_the_phase() -> None:
    """--no-submit never plans or runs tests."""
    fake_claude, fake_suite = FakeClaude(), FakeSuite(queued=[green_summary()])
    suite = run_phase(fake_claude, fake_suite, RunMode.DRY)
    assert suite.status is SuiteStatus.SKIPPED
    assert not fake_claude.calls
    assert not fake_suite.runs


def test_stuck_part_skips_the_phase() -> None:
    """A day with a stuck part gets no tests."""
    fake_claude, fake_suite = FakeClaude(), FakeSuite(queued=[green_summary()])
    stuck = Stuck(reason="no plan", round_number=1, runtime=NotMeasured(), spend=Spend())
    agents = SuiteAgents(ask=fake_claude, run_suite=fake_suite, run_mutation=FakeMutation())
    suite = phase.suite_for(DAY, settings().pipeline, {Part.ONE: stuck}, RunMode.SUBMIT, agents)
    assert suite.status is SuiteStatus.SKIPPED
    assert not fake_claude.calls
