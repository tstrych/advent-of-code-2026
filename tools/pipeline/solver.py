"""Plan → implement → verify → submit rounds for one part of one day.

Per part, up to `max_rounds` rounds of: Opus plans (resumed session on revisions) → Sonnet implements
(fresh session, PLAN.md is the hand-off) → `tools.check` + the real input → this module submits.
A STUCK implementer, a failing check or a wrong answer goes back to the planner; at most `max_submits`
wrong answers per part. A planner that is STUCK, or any NEED PACKAGE request, stops the part.
Budgets, models and commands come from the PipelineSettings passed in; revision prompts from config/prompts.
"""

from __future__ import annotations

import datetime as dt
import subprocess
import time
from typing import ClassVar

from config.sections.automation import PipelineSettings
from config.settings import project_root, prompt, settings
from tools.aoc import api
from tools.aoc.attempts import Verdict
from tools.pipeline.headless import ClaudeResult, claude
from tools.pipeline.journal import log
from tools.pipeline.ledger import NextRound, PartLedger, Role, Step
from tools.pipeline.report import PartResult
from tools.runner import run_part
from tools.runtime import python_executable


def package_request(text: str, pipeline: PipelineSettings) -> str:
    """Failure reason for a NEED PACKAGE request (what the user approves by email)."""
    marker = pipeline.need_package_marker
    request_text = text[text.find(marker) :] if marker in text else text
    detail = request_text[len(marker) :].strip()[: pipeline.package_detail_chars]
    return f"{pipeline.package_request_prefix}{detail}  (approve: `uv add <name>` in the project, then rerun)"


def missing_module(text: str) -> str:
    """The dotted module name of the first "No module named '...'" error in `text`, or ""."""
    opening = "No module named '"
    _, found, rest = text.partition(opening)
    name = rest.partition("'")[0] if found else ""
    pieces = name.split(".")
    valid = bool(name) and all(map(str.isidentifier, pieces))
    return name if valid else ""


def _requested_package(reply: str, check_output: str, marker: str) -> str:
    """The implementer's NEED PACKAGE text, or one built from a "No module named" error, else ""."""
    if marker in reply:
        return reply
    module = missing_module(check_output + reply)
    return f"{marker} {module}: solution imports it, not installed" if module else ""


def _implementation_problem(reply: ClaudeResult, check: subprocess.CompletedProcess[str], answer: str) -> str:
    """Why the implementation round failed, or "" when the check passes with an answer."""
    excerpt_chars = settings().pipeline.excerpt_chars
    if reply.gave_up:
        return f"The implementer gave up: {reply.reply[:excerpt_chars]}"
    if check.returncode != 0 or not answer:
        return f"After implementation the check fails: {check.stdout.strip()[:excerpt_chars]}"
    return ""


class PartSolver:
    """Plan → implement → verify → submit rounds for one part of one day."""

    accepted_verdicts: ClassVar[frozenset[str]] = frozenset((Verdict.RIGHT, Verdict.ALREADY_SOLVED))

    def __init__(self, day: int, part: int, pipeline: PipelineSettings, *, submit: bool) -> None:
        self.day = day
        self.part = part
        self.submit = submit
        self._pipeline = pipeline
        self._tag = f"day{day:02d} p{part}"
        self._plan_prompt = pipeline.plan_commands[part - 1].format(day=day)
        self._plan_session = ""
        self._ledger = PartLedger()

    def solve(self) -> PartResult:
        """Run rounds until solved, stopped, out of submissions or out of rounds."""
        if self.part == 2:
            api.cmd_puzzle(self.day)
        max_rounds = self._pipeline.max_rounds
        for round_no in range(1, max_rounds + 1):
            step = self._plan(round_no)
            if isinstance(step, NextRound):
                step = self._implement(round_no)
            if not isinstance(step, NextRound):
                return step
            if self._ledger.wrong_answers >= self._pipeline.max_submits:
                return self._ledger.outcome(
                    round_no,
                    reason=f"{self._ledger.wrong_answers} wrong answers were submitted; "
                    "no round found the wrong assumption about the real input",
                )
        last_problem = self._ledger.history[-1] if self._ledger.history else "?"
        reason = f"all {max_rounds} plan→implement rounds failed; last problem: {last_problem}"
        return self._ledger.outcome(max_rounds, reason=reason)

    def _ask(self, instruction: str, round_no: int, role: Role) -> ClaudeResult:
        """One headless Claude run, logged and recorded in the ledger."""
        planner = role is Role.PLAN
        model = self._pipeline.plan_model if planner else self._pipeline.impl_model
        log(f"{self._tag} round {round_no}: {role} ({model})")
        started_at = dt.datetime.now(dt.UTC).isoformat()
        reply = claude(instruction, self._plan_session if planner else "", model, self._pipeline)
        self._ledger.add_run(
            reply,
            {
                "part": self.part,
                "round": round_no,
                "role": role,
                "model": model,
                "session_id": reply.session_id,
                "started_at": started_at,
                "cost_usd": reply.cost_usd,
                "turns": reply.turns,
            },
        )
        return reply

    def _plan(self, round_no: int) -> Step:
        """Planner step (resumed session, so revisions build on what it already read); a result stops the part."""
        reply = self._ask(self._plan_prompt, round_no, Role.PLAN)
        self._plan_session = reply.session_id or self._plan_session
        excerpt = reply.reply[: self._pipeline.excerpt_chars]
        if self._pipeline.need_package_marker in reply.reply:
            self._ledger.history.append(f"round {round_no}: planner requests a package: {excerpt}")
            return self._ledger.outcome(round_no, reason=package_request(reply.reply, self._pipeline))
        if reply.gave_up:
            self._ledger.history.append(f"round {round_no}: planner gave up: {excerpt}")
            return self._ledger.outcome(round_no, reason=f"Opus (planner) couldn't produce a plan: {excerpt}")
        return NextRound()

    def _verify(self) -> tuple[subprocess.CompletedProcess[str], str]:
        """`tools.check` for the day plus the part on the real input (its runtime goes to the ledger)."""
        check = subprocess.run(
            [python_executable(), "-m", "tools.verify.check", str(self.day)],
            cwd=project_root(),
            capture_output=True,
            text=True,
        )
        real_run = run_part(self.day, self.part, settings().paths.input_file, settings().limits.part_timeout_s)
        self._ledger.runtime = real_run.get("seconds", self._ledger.runtime)
        return check, real_run.get("ans", "")

    def _implement(self, round_no: int) -> Step:
        """Implementer step (fresh session) + check + real input; NextRound means the planner revises next."""
        implement_prompt = self._pipeline.impl_command.format(day=self.day, part=self.part)
        reply = self._ask(implement_prompt, round_no, Role.IMPLEMENT)
        check, answer = self._verify()
        package = _requested_package(reply.reply, check.stdout, self._pipeline.need_package_marker)
        if package:
            excerpt = package[: self._pipeline.excerpt_chars]
            self._ledger.history.append(f"round {round_no}: implementer requests a package: {excerpt}")
            return self._ledger.outcome(round_no, reason=package_request(package, self._pipeline))
        problem = _implementation_problem(reply, check, answer)
        if problem:
            log(f"{self._tag} {problem}")
            self._ledger.history.append(f"round {round_no}: {problem}")
            self._plan_prompt = prompt("revise_after_problem").format(problem=problem, part=self.part, day=self.day)
            return NextRound()
        if not self.submit:
            self._ledger.history.append(f"round {round_no}: answer {answer} (dry run, not submitted)")
            return self._ledger.outcome(round_no, answer=answer)
        return self._submit_answer(round_no, answer)

    def _submit_answer(self, round_no: int, answer: str) -> Step:
        """Submit step (waits out rate limits); a wrong answer sends the verdict back to the planner."""
        rerun = self._pipeline.rerun
        verdict = api.submit(self.day, self.part, answer, offline=rerun)
        self._ledger.submissions += 1
        while verdict.startswith(Verdict.RATE_LIMITED):
            log(f"{self._tag} {verdict}; sleeping {self._pipeline.rate_limit_sleep_s}s")
            time.sleep(self._pipeline.rate_limit_sleep_s)
            verdict = api.submit(self.day, self.part, answer)
        action = "checked against the accepted answer" if rerun else "submitted"
        log(f"{self._tag} {action} {answer}: {verdict}")
        self._ledger.history.append(f"round {round_no}: {action} {answer} → {verdict}")
        if verdict in self.accepted_verdicts:
            return self._ledger.outcome(round_no, answer=answer)
        if not verdict.startswith(Verdict.REJECTED):
            self._ledger.wrong_answers += 1
        self._plan_prompt = prompt("revise_after_wrong").format(answer=answer, part=self.part, verdict=verdict)
        return NextRound()
