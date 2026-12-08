"""Second opinions: a planner replying STUCK is followed by a fresh planner told its reason (`planner_opinions`)."""

from __future__ import annotations

from config.sections.automation import PipelineSettings
from config.settings import prompt
from tools.answers import Part
from tools.pipeline.headless import ClaudeRun


def wants_second_opinion(reply: ClaudeRun, opinions: int, pipeline: PipelineSettings) -> bool:
    """The planner replied STUCK (not a crash or exhausted budget) and fewer than `planner_opinions` were asked."""
    return reply.gave_up and not reply.is_error and opinions < pipeline.planner_opinions


def second_opinion(day: int, part: Part, reason: str, pipeline: PipelineSettings) -> str:
    """The fresh planner's prompt: the part's planning command file, the earlier STUCK reason, rules before STUCK."""
    command = pipeline.plan_commands[part - 1].split()[0].removeprefix("/")
    return prompt("replan_after_stuck").format(day=day, part=part, command=command, reason=reason)
