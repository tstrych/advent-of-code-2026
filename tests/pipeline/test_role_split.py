"""Cost and tokens split six ways: plan · implement · test plan · test implement · review · fix."""

from __future__ import annotations

import pytest

from config.settings import settings
from tools.pipeline.accounting.spend import Phase, Role, split_lines
from tools.pipeline.accounting.usage import ModelUsage
from tools.pipeline.headless import ClaudeRun
from tools.pipeline.ledger import RunLedger, RunStart

pytestmark = pytest.mark.unit

TOKENS_STEP = 100
CENTS_PER_DOLLAR = 100


def tokens_for(role: Role) -> int:
    """Distinct token counts per role: plan 100, implement 200, … fix 600."""
    return (list(Role).index(role) + 1) * TOKENS_STEP


def dollars_for(role: Role) -> float:
    """One cent per token, so dollars identify the role too."""
    return tokens_for(role) / CENTS_PER_DOLLAR


def reply_for(role: Role, model: str) -> ClaudeRun:
    """A run whose tokens and dollars identify its role."""
    model_usage = ModelUsage(output_tokens=tokens_for(role), cost_usd=dollars_for(role))
    return ClaudeRun(cost_usd=dollars_for(role), tokens={model: model_usage})


def model_for(role: Role) -> str:
    """Opus plans; Sonnet implements, writes tests, reviews and fixes."""
    pipeline = settings().pipeline
    return pipeline.plan_model if role in {Role.PLAN, Role.TEST_PLAN} else pipeline.impl_model


@pytest.fixture
def ledger() -> RunLedger:
    """One run under each of the six roles."""
    part_ledger = RunLedger()
    for role in Role:
        model = model_for(role)
        part_ledger.add_run(reply_for(role, model), RunStart.now(Phase.TESTS, 1, role, model))
    return part_ledger


def test_cost_is_keyed_by_the_six_roles(ledger: RunLedger) -> None:
    """Every role keeps its own dollars."""
    assert ledger.cost == {role: dollars_for(role) for role in Role}


def test_role_tokens_stay_per_model(ledger: RunLedger) -> None:
    """Each role's tokens sit under the model that ran it."""
    opus = settings().pipeline.plan_model
    assert ledger.role_tokens[Role.TEST_PLAN][opus].output_tokens == tokens_for(Role.TEST_PLAN)


def test_model_totals_sum_every_role(ledger: RunLedger) -> None:
    """The per-model usage still adds the part and test roles together."""
    sonnet = settings().pipeline.impl_model
    sonnet_roles = (Role.IMPLEMENT, Role.TEST_IMPLEMENT, Role.REVIEW, Role.FIX)
    expected = sum(tokens_for(role) for role in sonnet_roles)
    assert ledger.tokens[sonnet].output_tokens == expected


def test_split_lines_name_every_role(ledger: RunLedger) -> None:
    """One e-mail line per role and model, in plan → fix order, with tokens and dollars."""
    role_lines = split_lines(ledger.role_tokens)[1:]
    first_words = [line.split()[0] for line in role_lines]
    assert first_words == ["plan", "implement", "test", "test", "review", "fix"]
    assert "600 tokens · $6.00" in role_lines[-1]
