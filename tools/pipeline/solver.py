"""Plan → implement → verify → submit rounds for one part of one day.

Per part, up to MAX_ROUNDS rounds of: Opus plans (resumed session on revisions) → Sonnet implements
(fresh session, PLAN.md is the hand-off) → `tools.check` + the real input → this module submits.
A STUCK implementer, a failing check or a wrong answer goes back to the planner; at most MAX_SUBMITS
wrong answers per part. A planner that is STUCK, or any NEED PACKAGE request, stops the part.
"""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
import time

from tools.aoc import api
from tools.common import DEFAULT_TIMEOUT, ROOT, run_part
from tools.ops import notify
from tools.pipeline.headless import NEED_PKG, ClaudeResult, claude
from tools.pipeline.journal import log
from tools.pipeline.ledger import PLAN_ROLE, PartLedger
from tools.pipeline.report import DEFAULT_IMPL_MODEL, DEFAULT_PLAN_MODEL, MAX_ROUNDS, PACKAGE_REQUEST, PartResult
from tools.publishing import agent_log

MAX_SUBMITS = 3
RATE_LIMIT_SLEEP_S = 65
EXCERPT_CHARS = 400
PACKAGE_DETAIL_CHARS = 300
PLAN_COMMANDS = ("/day {day}", "/part2 {day}")
IMPL_COMMAND = "/impl {day} {part}"
MISSING_MODULE = re.compile(r"No module named '([\w.]+)'")
ACCEPTED_VERDICTS = frozenset(("right", "already solved"))
REVISE_AFTER_PROBLEM = (
    "{problem}\nRevise the Part {part} section of days/day{day:02d}/output/PLAN.md so it "
    "can be implemented correctly within 60s (different algorithm if it was too slow). "
    "Planning only: do not write solution code."
)
REVISE_AFTER_WRONG = (
    "AoC rejected {answer} for part {part}: {verdict}. Examples pass, so the plan has a wrong "
    "assumption about the REAL input. Use `uv run aoc-peek`, re-read the puzzle, find the edge "
    "case and revise the Part {part} section of output/PLAN.md. Planning only: no solution code."
)


def package_request(text: str) -> str:
    """Failure reason for a NEED PACKAGE request (what the user approves by email)."""
    request_text = text[text.find(NEED_PKG) :] if NEED_PKG in text else text
    detail = request_text[len(NEED_PKG) :].strip()[:PACKAGE_DETAIL_CHARS]
    return f"{PACKAGE_REQUEST}{detail}  (approve: `uv add <name>` in the project, then rerun)"


def _requested_package(reply: str, check_output: str) -> str | None:
    """The implementer's NEED PACKAGE text, or one built from a "No module named" error, else None."""
    if NEED_PKG in reply:
        return reply
    missing = MISSING_MODULE.search(check_output + reply)
    if missing:
        return f"{NEED_PKG} {missing.group(1)}: solution imports it, not installed"
    return None


def _implementation_problem(reply: ClaudeResult, check: subprocess.CompletedProcess[str], answer: str | None) -> str:
    """Why the implementation round failed, or "" when the check passes with an answer."""
    if reply.gave_up:
        return f"The implementer gave up: {reply.reply[:EXCERPT_CHARS]}"
    if check.returncode != 0 or not answer:
        return f"After implementation the check fails: {check.stdout.strip()[:EXCERPT_CHARS]}"
    return ""


class PartSolver:
    """Plan → implement → verify → submit rounds for one part of one day."""

    def __init__(self, day: int, part: int, cfg: notify.AutoConfig, *, submit: bool) -> None:
        self.day = day
        self.part = part
        self.submit = submit
        self._cfg = cfg
        self._tag = f"day{day:02d} p{part}"
        self._plan_prompt = PLAN_COMMANDS[part - 1].format(day=day)
        self._plan_session: str | None = None
        self._ledger = PartLedger()

    def solve(self) -> PartResult:
        """Run rounds until solved, stopped, out of submissions or out of rounds."""
        if self.part == 2:
            api.cmd_puzzle(self.day)
        for round_no in range(1, MAX_ROUNDS + 1):
            outcome = self._plan(round_no) or self._implement(round_no)
            if outcome is not None:
                return outcome
            if self._ledger.wrong_answers >= MAX_SUBMITS:
                return self._ledger.outcome(
                    round_no,
                    reason=f"{self._ledger.wrong_answers} wrong answers were submitted; "
                    "no round found the wrong assumption about the real input",
                )
        last_problem = self._ledger.history[-1] if self._ledger.history else "?"
        reason = f"all {MAX_ROUNDS} plan→implement rounds failed; last problem: {last_problem}"
        return self._ledger.outcome(MAX_ROUNDS, reason=reason)

    def _ask(self, prompt: str, round_no: int, *, planner: bool) -> ClaudeResult:
        """One headless Claude run, logged and recorded in the ledger."""
        plan_model = self._cfg.get("plan_model", DEFAULT_PLAN_MODEL)
        model = plan_model if planner else self._cfg.get("impl_model", DEFAULT_IMPL_MODEL)
        role = PLAN_ROLE if planner else "implement"
        log(f"{self._tag} round {round_no}: {role} ({model})")
        started_at = dt.datetime.now(dt.UTC).isoformat()
        reply = claude(prompt, self._plan_session if planner else None, model, self._cfg)
        run: agent_log.RunRecord = {
            "part": self.part,
            "round": round_no,
            "role": role,
            "model": model,
            "session_id": reply.session_id,
            "started_at": started_at,
            "cost_usd": reply.cost_usd,
            "turns": reply.turns,
        }
        self._ledger.add_run(reply, run)
        return reply

    def _plan(self, round_no: int) -> PartResult | None:
        """Planner step (resumed session, so revisions build on what it already read); a result stops the part."""
        reply = self._ask(self._plan_prompt, round_no, planner=True)
        self._plan_session = reply.session_id or self._plan_session
        excerpt = reply.reply[:EXCERPT_CHARS]
        if NEED_PKG in reply.reply:
            self._ledger.history.append(f"round {round_no}: planner requests a package: {excerpt}")
            return self._ledger.outcome(round_no, reason=package_request(reply.reply))
        if reply.gave_up:
            self._ledger.history.append(f"round {round_no}: planner gave up: {excerpt}")
            return self._ledger.outcome(round_no, reason=f"Opus (planner) couldn't produce a plan: {excerpt}")
        return None

    def _verify(self) -> tuple[subprocess.CompletedProcess[str], str | None]:
        """`tools.check` for the day plus the part on the real input (its runtime goes to the ledger)."""
        check = subprocess.run(
            [sys.executable, "-m", "tools.verify.check", str(self.day)], cwd=ROOT, capture_output=True, text=True
        )
        real_run = run_part(self.day, self.part, "input.txt", DEFAULT_TIMEOUT)
        self._ledger.runtime = real_run.get("seconds", self._ledger.runtime)
        return check, real_run.get("ans")

    def _implement(self, round_no: int) -> PartResult | None:
        """Implementer step (fresh session) + check + real input; None means the planner revises next round."""
        implement_prompt = IMPL_COMMAND.format(day=self.day, part=self.part)
        reply = self._ask(implement_prompt, round_no, planner=False)
        check, answer = self._verify()
        package = _requested_package(reply.reply, check.stdout)
        if package:
            self._ledger.history.append(f"round {round_no}: implementer requests a package: {package[:EXCERPT_CHARS]}")
            return self._ledger.outcome(round_no, reason=package_request(package))
        problem = _implementation_problem(reply, check, answer)
        if problem or answer is None:
            log(f"{self._tag} {problem}")
            self._ledger.history.append(f"round {round_no}: {problem}")
            self._plan_prompt = REVISE_AFTER_PROBLEM.format(problem=problem, part=self.part, day=self.day)
            return None
        if not self.submit:
            self._ledger.history.append(f"round {round_no}: answer {answer} (dry run, not submitted)")
            return self._ledger.outcome(round_no, answer=answer)
        return self._submit_answer(round_no, answer)

    def _submit_answer(self, round_no: int, answer: str) -> PartResult | None:
        """Submit step (waits out rate limits); a wrong answer sends the verdict back to the planner."""
        rerun = bool(self._cfg.get("rerun"))
        verdict = api.submit(self.day, self.part, answer, offline=rerun)
        self._ledger.submissions += 1
        while verdict.startswith(api.RATE_LIMITED):
            log(f"{self._tag} {verdict}; sleeping {RATE_LIMIT_SLEEP_S}s")
            time.sleep(RATE_LIMIT_SLEEP_S)
            verdict = api.submit(self.day, self.part, answer)
        action = "checked against the accepted answer" if rerun else "submitted"
        log(f"{self._tag} {action} {answer}: {verdict}")
        self._ledger.history.append(f"round {round_no}: {action} {answer} → {verdict}")
        if verdict in ACCEPTED_VERDICTS:
            return self._ledger.outcome(round_no, answer=answer)
        if not verdict.startswith("rejected"):
            self._ledger.wrong_answers += 1
        self._plan_prompt = REVISE_AFTER_WRONG.format(answer=answer, part=self.part, verdict=verdict)
        return None
