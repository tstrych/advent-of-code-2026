"""The text of every turn the test phase hands an agent, filled from config/prompts and the settings."""

from __future__ import annotations

from config.settings import prompt, settings
from tools.kinds import SuiteSummary, missing_kinds
from tools.pipeline.suite.mutation import MutationReport


def mutants_prompt(day: int, mutation: MutationReport) -> str:
    """The writer's turn after too few mutants were caught: the score, the floor and the first survivors."""
    shown = mutation.survivors[: settings().testing.mutation_survivors_shown]
    return prompt("test_mutants").format(
        day=day,
        caught=mutation.caught,
        total=mutation.total,
        score=mutation.score,
        floor=settings().testing.day_mutation_floor,
        survivors="\n".join(f"- {name}" for name in shown) or "- none listed",
    )


def fix_prompt(day: int, summary: SuiteSummary) -> str:
    """The writer's turn on a red suite: missing kinds, coverage against the floor, the failing tests."""
    return prompt("test_fix").format(
        day=day,
        missing=", ".join(missing_kinds(summary)) or "none",
        coverage=summary["coverage"],
        floor=settings().testing.day_coverage_floor,
        failures="\n".join(f"- {failure}" for failure in summary["failures"]) or "- none",
    )


def replan_prompt(day: int, stuck: str) -> str:
    """The planner's turn on the writer's STUCK: judge it with evidence, correct the plan, or uphold it."""
    return prompt("test_replan").format(day=day, stuck=stuck, solution_bug=settings().testing.solution_bug_prefix)


def replanned_prompt(day: int, planner_reply: str) -> str:
    """The writer's turn after the planner's verdict, in the writer's own session."""
    return prompt("test_replanned").format(day=day, planner_reply=planner_reply)


def repair_prompt(day: int, bug: str) -> str:
    """The implementer's turn on a solution bug the planner confirmed: smallest fix, accepted answers kept."""
    return prompt("test_solution_bug").format(day=day, bug=bug)


def repaired_prompt(day: int, repair: str) -> str:
    """The writer's turn once the implementer fixed the bug, in the writer's own session."""
    return prompt("test_solution_fixed").format(day=day, repair=repair)
