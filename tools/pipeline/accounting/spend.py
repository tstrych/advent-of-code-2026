"""Who a headless Claude run worked as and at which stage, and the day's spend keyed by that role.

A day has six roles: Opus plans and Sonnet implements each part, Opus plans the day's tests and Sonnet writes
them, then a reviewer checks the day's diff and a separate fixer resolves the findings. Dollars come from each
run's `total_cost_usd`; tokens stay per model inside each role.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from config.settings import settings
from tools.answers import Part
from tools.pipeline.accounting import usage
from tools.publishing import agent_log


class Role(StrEnum):
    """Who a headless Claude run worked as (also the agent-log `role`)."""

    PLAN = "plan"
    IMPLEMENT = "implement"
    TEST_PLAN = "test plan"
    TEST_IMPLEMENT = "test implement"
    REVIEW = "review"
    FIX = "fix"


class Phase(StrEnum):
    """A stage of the day that is not a part: the test phase and the review loop."""

    TESTS = "Tests"
    REVIEW = "Review"


type Stage = Part | Phase


def stage_label(stage: Stage) -> str:
    """`Part 1`, `Part 2`, `Tests` or `Review`: the agent log's heading for the stage."""
    return f"Part {stage.value}" if isinstance(stage, Part) else stage.value


type Cost = dict[Role, float]
type RoleUsage = dict[Role, usage.Usage]


def no_cost() -> Cost:
    """Zero dollars for every role."""
    return dict.fromkeys(Role, 0)


@dataclass(frozen=True)
class Spend:
    """What a part or the test phase spent: dollars and tokens by role, time, turns, submissions, runs, history."""

    cost: Cost = field(default_factory=no_cost)
    tokens: usage.Usage = field(default_factory=dict)
    role_tokens: RoleUsage = field(default_factory=dict)
    seconds: float = 0
    turns: int = 0
    submissions: int = 0
    runs: list[agent_log.RunRecord] = field(default_factory=list)
    history: list[str] = field(default_factory=list)


def total_cost(costs: Iterable[Cost]) -> Cost:
    """Per-role sum of any number of costs."""
    summed = no_cost()
    for cost in costs:
        for role, dollars in cost.items():
            summed[role] += dollars
    return summed


def merge_role_usages(role_usages: Iterable[RoleUsage]) -> RoleUsage:
    """Per-role, per-model sum of any number of role usages."""
    summed: RoleUsage = {}
    for role_usage in role_usages:
        for role, model_usage in role_usage.items():
            summed[role] = usage.merge(summed.get(role, {}), model_usage)
    return summed


def _role_line(role: Role, model: str, model_usage: usage.ModelUsage) -> str:
    pipeline = settings().pipeline
    role_width, model_width = pipeline.role_column_width, pipeline.usage_model_column_width
    tokens = f"{model_usage.total_tokens:>{pipeline.token_column_width},}"
    return f"  {role:<{role_width}} {model:<{model_width}} {tokens} tokens · ${model_usage.cost_usd:.2f}"


def split_lines(role_usage: RoleUsage) -> list[str]:
    """E-mail section: tokens and list-price dollars per role and model, in plan → fix order."""
    lines = ["Spend by role (plan · implement · test plan · test implement · review · fix), API list price:"]
    for role in Role:
        per_model = role_usage.get(role, {})
        if not per_model:
            width = settings().pipeline.role_column_width
            lines.append(f"  {role:<{width}} -")
        lines.extend(_role_line(role, model, per_model[model]) for model in sorted(per_model))
    return lines
