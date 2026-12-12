"""The test phase's mutation round: a green suite must also catch enough mutants, with one extra writer turn."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.pipeline.fakes import (
    FakeClaude,
    FakeMutation,
    FakeSuite,
    green_summary,
    red_summary,
    strong_mutation,
    weak_mutation,
)
from tools.answers import Part
from tools.pipeline.headless import Resume
from tools.pipeline.ledger import PartOutcome, RunMode, SolvedEarlier
from tools.pipeline.suite import instructions, phase
from tools.pipeline.suite.mutation import MutationReport
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus, red_digest, suite_section_lines
from tools.pipeline.suite.turns import SuiteAgents

pytestmark = pytest.mark.functional

DAY = 3
WRITER_TURNS_BEFORE_MUTANTS = 2


def run_mutation_phase(suite: FakeSuite, mutation: FakeMutation, fake_claude: FakeClaude) -> SuiteOutcome:
    """The phase for a day whose two parts are solved, on a submit run."""
    outcomes: dict[Part, PartOutcome] = {Part.ONE: SolvedEarlier(answer="1"), Part.TWO: SolvedEarlier(answer="2")}
    agents = SuiteAgents(ask=fake_claude, run_suite=suite, run_mutation=mutation)
    return phase.suite_for(DAY, settings().pipeline, outcomes, RunMode.SUBMIT, agents)


def test_strong_mutation_is_green_at_once() -> None:
    """Green suite and enough mutants caught: GREEN, mutation run once, no extra turn."""
    fake_claude, mutation = FakeClaude(), FakeMutation()
    suite = run_mutation_phase(FakeSuite(queued=[green_summary()]), mutation, fake_claude)
    assert suite.status is SuiteStatus.GREEN
    assert suite.mutation == strong_mutation()
    assert (mutation.runs, len(fake_claude.calls)) == (1, WRITER_TURNS_BEFORE_MUTANTS)


def test_weak_then_strong_mutation_is_green() -> None:
    """Too few caught: one writer turn with the mutants prompt in the writer's session, then strong is GREEN."""
    fake_claude, mutation = FakeClaude(), FakeMutation(queued=[weak_mutation(), strong_mutation()])
    fake_suite = FakeSuite(queued=[green_summary()])
    suite = run_mutation_phase(fake_suite, mutation, fake_claude)
    assert suite.status is SuiteStatus.GREEN
    assert (mutation.runs, fake_suite.runs, suite.fix_rounds) == (2, 2, 1)
    mutants_turn, session, _model = fake_claude.calls[-1]
    assert mutants_turn == instructions.mutants_prompt(DAY, weak_mutation())
    writer_model = settings().pipeline.impl_model
    assert session == Resume(session_id=f"session-{writer_model}")


def test_still_weak_mutation_is_red() -> None:
    """Still too few caught after the extra turn: RED, and the red digest names the mutation score."""
    mutation = FakeMutation(queued=[weak_mutation()])
    suite = run_mutation_phase(FakeSuite(queued=[green_summary()]), mutation, FakeClaude())
    assert suite.status is SuiteStatus.RED
    assert weak_mutation().text() in red_digest(suite)
    assert any(weak_mutation().text() in line for line in suite_section_lines(suite))


def test_suite_broken_by_the_mutants_turn_is_red() -> None:
    """When the extra turn turns the suite red, mutation is not re-run and the suite is RED."""
    mutation = FakeMutation(queued=[weak_mutation()])
    fake_suite = FakeSuite(queued=[green_summary(), red_summary()])
    suite = run_mutation_phase(fake_suite, mutation, FakeClaude())
    assert suite.status is SuiteStatus.RED
    assert mutation.runs == 1
    assert suite.summary == red_summary()


def test_red_suite_never_mutates() -> None:
    """Mutation testing only runs on a green suite; a red one reports mutation not run."""
    mutation = FakeMutation()
    suite = run_mutation_phase(FakeSuite(queued=[red_summary()]), mutation, FakeClaude())
    assert suite.status is SuiteStatus.RED
    assert not mutation.runs
    assert suite.mutation == MutationReport.none()


def test_mutants_prompt_names_score_and_survivors() -> None:
    """The prompt names the day, caught/total, the floor and each shown survivor; none listed says so."""
    weak = weak_mutation()
    text = instructions.mutants_prompt(DAY, weak)
    assert f"{weak.caught} of {weak.total}" in text
    floor = settings().testing.day_mutation_floor
    assert f"floor {floor:.0f}%" in text
    assert all(f"- {name}" in text for name in weak.survivors)
    assert "- none listed" in instructions.mutants_prompt(DAY, MutationReport(caught=1, total=2, survivors=()))
