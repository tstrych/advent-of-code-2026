"""The daily status report: the e-mail (subject + body) built from the parts' outcomes, tests and review.

A day is pushed to GitHub only when its parts are solved, its test suite is green and its review is not open; a red
suite or an open review keeps the e-mail in output/emails locally and pushes nothing.
"""

from __future__ import annotations

from pydantic import Field

from config.sections.automation import PipelineSettings
from config.settings import project_root, settings
from lib.records import Record
from tools.answers import Part
from tools.pipeline import metrics
from tools.pipeline.accounting import usage
from tools.pipeline.accounting.spend import Role, RoleUsage, merge_role_usages, split_lines, total_cost
from tools.pipeline.ledger import PartOutcome, RunMode, Seconds, Solved, SolvedEarlier, Stuck
from tools.pipeline.review.outcome import (
    ReviewOutcome,
    ReviewStatus,
    review_open_digest,
    review_section_lines,
    review_subject_tags,
)
from tools.pipeline.solving.solver import plan_command
from tools.pipeline.suite.outcome import SuiteOutcome, SuiteStatus, red_digest, suite_section_lines, suite_subject_tags
from tools.publishing import github, pull_request


def day_tokens(outcomes: dict[Part, PartOutcome], suite: SuiteOutcome, review: ReviewOutcome) -> usage.Usage:
    """The day's tokens per model: every part, the test phase and the review loop."""
    part_tokens = [outcome.spend.tokens for outcome in outcomes.values()]
    return usage.merge_all([*part_tokens, suite.spend.tokens, review.spend.tokens])


def day_role_tokens(outcomes: dict[Part, PartOutcome], suite: SuiteOutcome, review: ReviewOutcome) -> RoleUsage:
    """The day's tokens per role and model: every part, the test phase and the review loop."""
    part_tokens = [outcome.spend.role_tokens for outcome in outcomes.values()]
    return merge_role_usages([*part_tokens, suite.spend.role_tokens, review.spend.role_tokens])


def day_cost(outcomes: dict[Part, PartOutcome], suite: SuiteOutcome, review: ReviewOutcome) -> float:
    """The day's dollars over all six roles."""
    part_costs = [outcome.spend.cost for outcome in outcomes.values()]
    return sum(total_cost([*part_costs, suite.spend.cost, review.spend.cost]).values())


def solved_rounds(outcomes: dict[Part, PartOutcome]) -> str:
    """Which round solved each part, like "p1 round 1, p2 round 3" (parts solved earlier are left out)."""
    solved = {part: outcome for part, outcome in outcomes.items() if isinstance(outcome, Solved)}
    labels = [f"{part.key} round {outcome.round_number}" for part, outcome in solved.items()]
    return ", ".join(labels)


def solved_status(mode: RunMode, outcomes: dict[Part, PartOutcome]) -> str:
    """Like "solved ⭐⭐ (p1 round 1, p2 round 3)": a re-run says it was only verified; one star per part."""
    rerun = mode is RunMode.RERUN
    verb = "re-solved (verified against accepted answers, not submitted)" if rerun else "solved"
    return f"{verb} {'⭐' * len(outcomes)} ({solved_rounds(outcomes)})"


def leaves_closing_star(day: int, mode: RunMode) -> bool:
    """True when part 2 was left out because the day's second star is the event's closing one."""
    return mode is not RunMode.DRY and Part.TWO not in mode.parts_of(day)


def runtime_text(outcome: PartOutcome) -> str:
    """The solution's real-input runtime, or "n/a" when it was not measured in this run."""
    if isinstance(outcome, SolvedEarlier) or not isinstance(outcome.runtime, Seconds):
        return "n/a"
    return f"{outcome.runtime.elapsed:.3f}s"


def part_heading(part: Part, outcome: PartOutcome, max_rounds: int) -> str:
    """`Part N: SOLVED in round R of M: answer X`, `... in earlier run ...`, or STUCK with the reason."""
    match outcome:
        case Solved(answer=answer, round_number=round_number):
            return f"Part {part}: SOLVED in round {round_number} of {max_rounds}: answer {answer}"
        case SolvedEarlier(answer=answer):
            return f"Part {part}: SOLVED in earlier run: answer {answer}"
        case Stuck(reason=reason, round_number=round_number):
            return f"Part {part}: STUCK in round {round_number} of {max_rounds}\n  Reason: {reason}"


def keep_locally(day: int, subject: str, body: str, digest: str) -> str:
    """Archive the e-mail without pushing the day, and open an issue with it so the red day shows on GitHub."""
    archived = github.archive_email(day, subject, body)
    issue = pull_request.open_issue(subject, archived)
    return f"NOT published ({digest}); e-mail kept locally in {archived}; {issue}"


class DayReport(Record):
    """The status email for one day's run."""

    day: int
    outcomes: dict[Part, PartOutcome]
    pipeline: PipelineSettings
    mode: RunMode
    suite: SuiteOutcome
    review: ReviewOutcome
    tokens: usage.Usage = Field(default_factory=dict)

    @property
    def stuck_parts(self) -> dict[Part, Stuck]:
        """The parts that were not solved, in order (the first one is the part that failed)."""
        return {part: outcome for part, outcome in self.outcomes.items() if isinstance(outcome, Stuck)}

    def subject(self) -> str:
        """Status (solved with rounds, dry run, STUCK, package request), the tests verdict and the list-price cost."""
        cost_tag = f"${usage.total(self.tokens).cost_usd:.2f}"
        stuck = self.stuck_parts
        if stuck:
            failed = next(iter(stuck))
            return f"{self._failure_subject(failed, stuck[failed])} · {cost_tag}"
        if self.mode is RunMode.DRY:
            return f"Advent of Code day {self.day}: dry run OK ({solved_rounds(self.outcomes)}) · {cost_tag}"
        phase_tags = (*suite_subject_tags(self.suite), *review_subject_tags(self.review))
        tags = " · ".join((*phase_tags, cost_tag))
        status = solved_status(self.mode, self.outcomes)
        return f"Advent of Code {settings().website.year} day {self.day}: {status} · {tags}"

    def body(self) -> str:
        """Per part: status + round, reason, history, cost; then resume hint, total cost and models."""
        lines: list[str] = []
        for part, outcome in self.outcomes.items():
            lines.extend(self._part_lines(part, outcome))
        if leaves_closing_star(self.day, self.mode):
            lines.append(f"{self.pipeline.closing_star_note}\n")
        stuck = self.stuck_parts
        if stuck:
            first_stuck = next(iter(stuck))
            resume = plan_command(self.pipeline, self.day, first_stuck)
            lines.append(f"Resume manually: cd {project_root()} && claude, then {resume}")
        lines.extend(suite_section_lines(self.suite))
        lines.extend(review_section_lines(self.review))
        lines.append(self._footer())
        lines.extend(metrics.code_stats(self.day).describe())
        lines.extend(usage.report_lines(self.tokens))
        lines.extend(split_lines(day_role_tokens(self.outcomes, self.suite, self.review)))
        return "\n".join(lines)

    def publish(self) -> str:
        """Push the day (solved, green, reviewed) and this e-mail; dry, stuck, red or open-review days push nothing."""
        if self.mode is RunMode.DRY:
            return "dry run, not published"
        if self.stuck_parts:
            first_stuck = next(iter(self.stuck_parts))
            return keep_locally(self.day, self.subject(), self.body(), f"part {first_stuck} STUCK")
        if self.suite.status is SuiteStatus.RED:
            return keep_locally(self.day, self.subject(), self.body(), red_digest(self.suite))
        if self.review.status is ReviewStatus.OPEN:
            return keep_locally(self.day, self.subject(), self.body(), review_open_digest(self.review))
        runs = [run for outcome in self.outcomes.values() for run in outcome.spend.runs]
        runs.extend(self.suite.spend.runs)
        runs.extend(self.review.spend.runs)
        return github.publish_day(self.day, self.subject(), self.body(), runs)

    def _failure_subject(self, failed: int, stuck: Stuck) -> str:
        reason = stuck.reason
        prefix = f"Advent of Code {settings().website.year} day {self.day} part {failed}"
        if reason.startswith(self.pipeline.package_request_prefix):
            package = reason.removeprefix(self.pipeline.package_request_prefix)
            return f"{prefix}: needs a package: {package[: self.pipeline.subject_package_chars]}"
        return f"{prefix}: STUCK: {reason[: self.pipeline.subject_reason_chars]}"

    def _footer(self) -> str:
        """Total cost and the models used."""
        part_seconds = sum(outcome.spend.seconds for outcome in self.outcomes.values())
        phase_seconds = self.suite.spend.seconds + self.review.spend.seconds
        elapsed = metrics.format_elapsed(part_seconds + phase_seconds)
        dollars = day_cost(self.outcomes, self.suite, self.review)
        plan_model, impl_model = self.pipeline.plan_model, self.pipeline.impl_model
        return f"Day total: {elapsed} · ${dollars:.2f} · models: {plan_model} (plan) → {impl_model} (implement)\n"

    def _part_lines(self, part: Part, outcome: PartOutcome) -> list[str]:
        spend = outcome.spend
        lines = [part_heading(part, outcome, self.pipeline.max_rounds)]
        lines.extend(f"  - {event}" for event in spend.history)
        lines.append(
            f"  took {metrics.format_elapsed(spend.seconds)} · {spend.turns} Claude turns · "
            f"{spend.submissions} submission(s) · solution runs in {runtime_text(outcome)}"
        )
        plan_cost, impl_cost = spend.cost[Role.PLAN], spend.cost[Role.IMPLEMENT]
        plan_model, impl_model = self.pipeline.plan_model, self.pipeline.impl_model
        lines.append(f"  cost: plan ({plan_model}) ${plan_cost:.2f} + implement ({impl_model}) ${impl_cost:.2f}\n")
        return lines


def record_usage(report: DayReport) -> None:
    """Append the day's tokens to the usage log."""
    usage.record(report.day, report.tokens)
