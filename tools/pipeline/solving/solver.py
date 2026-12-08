"""Plan → implement → verify → submit rounds for one part of one day.

Per part, up to `max_rounds` rounds of: Opus plans (resumed session on revisions) → Sonnet implements
(fresh session, PLAN.md is the hand-off) → `advent-of-code-check --diff` + the real input → this module submits.
A plan whose `## Vocabulary` is missing or repeats a word gets one planner turn to fix it (solving.vocabulary).
A STUCK implementer, a failing check or a wrong answer goes back to the planner; at most `max_submits`
wrong answers per part. A planner replying STUCK gets a fresh second opinion told the reason (`planner_opinions`
planners in all); the last one STUCK, a crashed planner or any NEED PACKAGE request stops the part.
Budgets, models and commands come from the PipelineSettings passed in; revision prompts from config/prompts.
"""

from __future__ import annotations

import time
from typing import ClassVar

from config.sections.automation import PipelineSettings
from config.settings import prompt
from tools.answers import Part
from tools.pipeline import journal, ledger
from tools.pipeline.accounting.spend import Role
from tools.pipeline.headless import ClaudeRun, NewSession, Session, claude, continued
from tools.pipeline.solving.opinions import second_opinion, wants_second_opinion
from tools.pipeline.solving.packages import package_request
from tools.pipeline.solving.rounds import round_outcome, verify
from tools.pipeline.solving.vocabulary import plan_vocabulary_problems
from tools.website import api
from tools.website.attempts import Verdict


def plan_command(pipeline: PipelineSettings, day: int, part: Part) -> str:
    """The planner's slash command for a part (`/day N` or `/part2 N` by default), also how a human resumes it."""
    return pipeline.plan_commands[part - 1].format(day=day)


class PartSolver:
    """Plan → implement → verify → submit rounds for one part of one day."""

    accepted_verdicts: ClassVar[frozenset[Verdict]] = frozenset((Verdict.RIGHT, Verdict.ALREADY_SOLVED))

    def __init__(self, day: int, part: Part, pipeline: PipelineSettings, mode: ledger.RunMode) -> None:
        """A fresh ledger for the part; `mode` decides whether answers are submitted, checked offline or neither."""
        self.day = day
        self.part = part
        self.mode = mode
        self._pipeline = pipeline
        self._tag = f"day{day:02d} {part.key}"
        self._plan_prompt = plan_command(pipeline, day, part)
        self._plan_session: Session = NewSession()
        self._ledger = ledger.RunLedger()

    def solve(self) -> ledger.Solved | ledger.Stuck:
        """Run rounds until solved, stopped, out of submissions or out of rounds."""
        if self.part is Part.TWO:
            api.fetch_puzzle(self.day)
        max_rounds = self._pipeline.max_rounds
        for round_number in range(1, max_rounds + 1):
            step = self._plan(round_number)
            if isinstance(step, ledger.NextRound):
                step = self._implement(round_number)
            if not isinstance(step, ledger.NextRound):
                return step
            if self._ledger.wrong_answers >= self._pipeline.max_submits:
                return self._ledger.stuck(
                    round_number,
                    f"{self._ledger.wrong_answers} wrong answers were submitted; "
                    "no round found the wrong assumption about the real input",
                )
        last_problem = self._ledger.history[-1] if self._ledger.history else "?"
        reason = f"all {max_rounds} plan→implement rounds failed; last problem: {last_problem}"
        return self._ledger.stuck(max_rounds, reason)

    def _ask(self, instruction: str, round_number: int, role: Role) -> ClaudeRun:
        """One headless Claude run, logged and recorded in the ledger."""
        planner = role is Role.PLAN
        model = self._pipeline.plan_model if planner else self._pipeline.impl_model
        journal.log(f"{self._tag} round {round_number}: {role} ({model})")
        start = ledger.RunStart.now(self.part, round_number, role, model)
        reply = claude(instruction, self._plan_session if planner else NewSession(), model, self._pipeline)
        self._ledger.add_run(reply, start)
        return reply

    def _plan(self, round_number: int) -> ledger.Step:
        """Planner step (resumed session, so revisions build on what it already read); a result stops the part."""
        reply = self._ask(self._plan_prompt, round_number, Role.PLAN)
        opinions = 1
        while wants_second_opinion(reply, opinions, self._pipeline):
            opinions += 1
            reason = reply.reply
            self._ledger.history.append(
                f"round {round_number}: planner gave up: {reason[: self._pipeline.excerpt_chars]}"
            )
            self._plan_session = NewSession()
            instruction = second_opinion(self.day, self.part, reason, self._pipeline)
            reply = self._ask(instruction, round_number, Role.PLAN)
        self._plan_session = continued(self._plan_session, reply.session)
        excerpt = reply.reply[: self._pipeline.excerpt_chars]
        if self._pipeline.need_package_marker in reply.reply:
            self._ledger.history.append(f"round {round_number}: planner requests a package: {excerpt}")
            return self._ledger.stuck(round_number, package_request(reply.reply, self._pipeline))
        if reply.gave_up:
            self._ledger.history.append(f"round {round_number}: planner gave up: {excerpt}")
            return self._ledger.stuck(
                round_number, f"the planner ({self._pipeline.plan_model}) couldn't produce a plan: {excerpt}"
            )
        problems = plan_vocabulary_problems(self.day)
        if problems:
            self._fix_vocabulary(round_number, problems)
        return ledger.NextRound()

    def _fix_vocabulary(self, round_number: int, problems: list[str]) -> None:
        """One planner turn on the plan's vocabulary; still broken, the history says so and the round goes on."""
        journal.log(f"{self._tag} round {round_number}: plan vocabulary: {'; '.join(problems)}")
        instruction = prompt("plan_vocabulary").format(problems="\n".join(problems), day=self.day)
        reply = self._ask(instruction, round_number, Role.PLAN)
        self._plan_session = continued(self._plan_session, reply.session)
        remaining = plan_vocabulary_problems(self.day)
        if remaining:
            self._ledger.history.append(f"round {round_number}: plan vocabulary still broken: {'; '.join(remaining)}")

    def _implement(self, round_number: int) -> ledger.Step:
        """Implementer step (fresh session) + check + real input; ledger.NextRound means the planner revises next."""
        implement_prompt = self._pipeline.impl_command.format(day=self.day, part=self.part)
        reply = self._ask(implement_prompt, round_number, Role.IMPLEMENT)
        verified = verify(self.day, self.part, self._pipeline)
        self._ledger.runtime = verified.runtime_or(self._ledger.runtime)
        match round_outcome(reply, verified.check, verified.real_run, self._pipeline.need_package_marker):
            case ledger.PackageNeeded(request=package):
                excerpt = package[: self._pipeline.excerpt_chars]
                self._ledger.history.append(f"round {round_number}: implementer requests a package: {excerpt}")
                return self._ledger.stuck(round_number, package_request(package, self._pipeline))
            case ledger.Problem(reason=problem):
                journal.log(f"{self._tag} {problem}")
                self._ledger.history.append(f"round {round_number}: {problem}")
                revise = prompt("revise_after_problem")
                self._plan_prompt = revise.format(problem=problem, part=self.part, day=self.day)
                return ledger.NextRound()
            case ledger.Verified(answer=answer) if self.mode is ledger.RunMode.DRY:
                self._ledger.history.append(f"round {round_number}: answer {answer} (dry run, not submitted)")
                return self._ledger.solved(round_number, answer)
            case ledger.Verified(answer=answer):
                return self._submit_answer(round_number, answer)

    def _submit_answer(self, round_number: int, answer: str) -> ledger.Step:
        """Submit step (waits out rate limits); a wrong answer sends the verdict back to the planner."""
        rerun = self.mode is ledger.RunMode.RERUN
        outcome = api.submit(self.day, self.part, answer, offline=rerun)
        self._ledger.submissions += 1
        while outcome.verdict is Verdict.RATE_LIMITED:
            journal.log(f"{self._tag} {outcome}; sleeping {self._pipeline.rate_limit_sleep_s}s")
            time.sleep(self._pipeline.rate_limit_sleep_s)
            outcome = api.submit(self.day, self.part, answer)
        action = "checked against the accepted answer" if rerun else "submitted"
        journal.log(f"{self._tag} {action} {answer}: {outcome}")
        self._ledger.history.append(f"round {round_number}: {action} {answer} → {outcome}")
        if outcome.verdict in self.accepted_verdicts:
            return self._ledger.solved(round_number, answer)
        if outcome.verdict is not Verdict.REJECTED:
            self._ledger.wrong_answers += 1
        revise = prompt("revise_after_wrong")
        self._plan_prompt = revise.format(answer=answer, part=self.part, verdict=str(outcome))
        return ledger.NextRound()
