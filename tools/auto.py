"""Autonomous daily run: fetch → Opus plans → Sonnet implements → verify → submit → email.

  aoc-auto                 the latest day whose human head start (grace_hours, default 23.5) is over;
                           exits quietly outside the event
  aoc-auto 3               a specific day (resumes: parts already solved are skipped)
  aoc-auto 3 --no-submit   solve + verify only, email/print the answers it would submit
  aoc-auto 3 --rerun       re-solve a solved day: no AoC submission, no e-mail; answers are checked
                           against the ones AoC accepted, then the day is published

Per part, up to MAX_ROUNDS rounds of: Opus plans (resumed session on revisions) → Sonnet implements
(fresh session, PLAN.md is the hand-off) → `tools.check` + the real input → this script submits.
Submissions are made by THIS script, not by Claude, so the LLM can never spam AoC.
A STUCK implementer, a failing check or a wrong answer ("too high/low") goes back to the planner;
at most MAX_SUBMITS wrong answers per part. A planner that is STUCK, or any NEED PACKAGE request,
stops the part. The email reports the round each part was solved in, or the reason plus history.
Config: .aoc-auto.json  {"plan_model": "claude-opus-5-5", "impl_model": "claude-sonnet-5-5",
"budget_usd": 3, "timeout_s": 2400, "last_day": 12, "smtp_env": "~/path/to/smtp.env"}
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from tools import agent_log, aoc_api, new_day, notify, usage
from tools.common import DEFAULT_TIMEOUT, ROOT, load_answers, run_part
from tools.report import (
    DEFAULT_IMPL_MODEL,
    DEFAULT_PLAN_MODEL,
    MAX_ROUNDS,
    PACKAGE_REQUEST,
    Cost,
    DayReport,
    PartResult,
    solved_earlier,
)

CLAUDE = notify.config().get("claude_bin", str(Path.home() / ".local/bin/claude"))
MAX_SUBMITS = 3
DEFAULT_BUDGET_USD = 3
DEFAULT_CLAUDE_TIMEOUT_S = 2400
DEFAULT_LAST_DAY = 12
DEFAULT_GRACE_HOURS = 23.5
DECEMBER = 12
AOC_TIMEZONE = dt.timezone(dt.timedelta(hours=-5))
RATE_LIMIT_SLEEP_S = 65
EXCERPT_CHARS = 400
PACKAGE_DETAIL_CHARS = 300
CLAUDE_ERROR_TAIL_CHARS = 500
ALLOWED = (
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "Bash(uv run aoc-check:*)",
    "Bash(uv run aoc-scale:*)",
    "Bash(uv run aoc-peek:*)",
    "Bash(uv run aoc-explore:*)",
    "Bash(uv run aoc-lint:*)",
    "Bash(head:*)",
    "Bash(wc:*)",
)
DENIED = (
    "Bash(uv add:*)",
    "Bash(uv pip:*)",
    "Bash(uv sync:*)",
    "Bash(pip:*)",
    "Bash(pip3:*)",
    "Bash(python3 -m pip:*)",
    "Bash(brew:*)",
    "Bash(npm:*)",
    "Edit(pyproject.toml)",
    "Edit(uv.lock)",
)
PLAN_COMMANDS = ("/day {day}", "/part2 {day}")
IMPL_COMMAND = "/impl {day} {part}"
NEED_PKG = "NEED PACKAGE:"
MISSING_MODULE = re.compile(r"No module named '([\w.]+)'")
RULES = (
    "You are running unattended: nobody will answer questions. Do NOT submit; the runner does. "
    "You may NOT install packages or edit pyproject.toml/uv.lock. Use the stdlib + what's in pyproject.toml. "
    f"If a package is truly required, reply starting with '{NEED_PKG} <name>: <why the available tools fail>'. "
    "Use Bash ONLY for single `uv run aoc-*` commands: no cd, &&, ;, pipes, cat, ls or python -c. "
    "Read files with Read, list with Glob, search with Grep. To analyse the real input, write "
    "days/dayNN/solution/explore.py with explore(text) -> summary and run `uv run aoc-explore N`. "
    "Finish with one short line. If you cannot do your job trustworthily (ambiguous puzzle, plan "
    "can't fit 60s, examples won't pass), reply starting with 'STUCK:' and one sentence saying "
    "exactly where and why."
)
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


@dataclass(frozen=True)
class ClaudeResult:
    """What the runner uses from `claude -p --output-format json`."""

    reply: str = ""
    is_error: bool = False
    cost_usd: float = 0
    session_id: str | None = None
    turns: int = 0
    tokens: usage.Usage = field(default_factory=dict)

    @classmethod
    def from_json(cls, output: dict[str, object]) -> ClaudeResult:
        """Read the CLI's JSON object (keys result, is_error, total_cost_usd, session_id, modelUsage)."""
        cost = output.get("total_cost_usd")
        session_id = output.get("session_id")
        turns = output.get("num_turns")
        return cls(
            reply=str(output.get("result") or "").strip(),
            is_error=bool(output.get("is_error")),
            cost_usd=float(cost) if isinstance(cost, int | float) else 0,
            session_id=session_id if isinstance(session_id, str) else None,
            turns=turns if isinstance(turns, int) else 0,
            tokens=usage.from_cli_output(output),
        )

    @property
    def gave_up(self) -> bool:
        """The run failed or the model replied STUCK."""
        return self.is_error or self.reply.startswith("STUCK")


def log(message: str) -> None:
    """Print with a timestamp and append to logs/auto.log."""
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {message}"
    print(line, flush=True)
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    with (log_dir / "auto.log").open("a") as log_file:
        log_file.write(f"{line}\n")


def claude(prompt: str, session: str | None, model: str, cfg: notify.AutoConfig) -> ClaudeResult:
    """Run the Claude Code CLI headless with the unattended permissions; resume `session` if given."""
    command = [CLAUDE, "-p", prompt, "--output-format", "json", "--model", model]
    command += ["--max-budget-usd", str(cfg.get("budget_usd", DEFAULT_BUDGET_USD))]
    command += ["--permission-mode", "acceptEdits", "--allowedTools", *ALLOWED, "--disallowedTools", *DENIED]
    command += ["--append-system-prompt", RULES]
    if session:
        command += ["--resume", session]
    timeout = cfg.get("timeout_s", DEFAULT_CLAUDE_TIMEOUT_S)
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ClaudeResult(reply="claude timed out", is_error=True)
    try:
        output = json.loads(completed.stdout)
    except json.JSONDecodeError:
        output = None
    if isinstance(output, dict):
        return ClaudeResult.from_json(output)
    return ClaudeResult(reply=(completed.stderr or completed.stdout)[-CLAUDE_ERROR_TAIL_CHARS:], is_error=True)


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
        self._cost: Cost = {"plan": 0, "impl": 0}
        self._tokens: usage.Usage = {}
        self._runs: list[agent_log.RunRecord] = []
        self._started = time.monotonic()
        self._runtime: float | None = None
        self._turns = 0
        self._submissions = 0
        self._history: list[str] = []
        self._wrong_answers = 0

    def solve(self) -> PartResult:
        """Run rounds until solved, stopped, out of submissions or out of rounds."""
        if self.part == 2:
            aoc_api.cmd_puzzle(self.day)
        for round_no in range(1, MAX_ROUNDS + 1):
            outcome = self._plan(round_no) or self._implement(round_no)
            if outcome is not None:
                return outcome
            if self._wrong_answers >= MAX_SUBMITS:
                return self._outcome(
                    round_no,
                    reason=f"{self._wrong_answers} wrong answers were submitted; "
                    "no round found the wrong assumption about the real input",
                )
        last_problem = self._history[-1] if self._history else "?"
        reason = f"all {MAX_ROUNDS} plan→implement rounds failed; last problem: {last_problem}"
        return self._outcome(MAX_ROUNDS, reason=reason)

    def _ask(self, prompt: str, round_no: int, *, planner: bool) -> ClaudeResult:
        """One headless Claude run with all bookkeeping: log, cost, tokens, turns, agent-log record."""
        plan_model = self._cfg.get("plan_model", DEFAULT_PLAN_MODEL)
        model = plan_model if planner else self._cfg.get("impl_model", DEFAULT_IMPL_MODEL)
        role = "plan" if planner else "implement"
        log(f"{self._tag} round {round_no}: {role} ({model})")
        started_at = dt.datetime.now(dt.UTC).isoformat()
        reply = claude(prompt, self._plan_session if planner else None, model, self._cfg)
        if planner:
            self._cost["plan"] += reply.cost_usd
        else:
            self._cost["impl"] += reply.cost_usd
        self._tokens = usage.merge(self._tokens, reply.tokens)
        self._turns += reply.turns
        self._runs.append(
            {
                "part": self.part,
                "round": round_no,
                "role": role,
                "model": model,
                "session_id": reply.session_id,
                "started_at": started_at,
                "cost_usd": reply.cost_usd,
                "turns": reply.turns,
            }
        )
        return reply

    def _plan(self, round_no: int) -> PartResult | None:
        """Planner step (resumed session, so revisions build on what it already read); a result stops the part."""
        reply = self._ask(self._plan_prompt, round_no, planner=True)
        self._plan_session = reply.session_id or self._plan_session
        excerpt = reply.reply[:EXCERPT_CHARS]
        if NEED_PKG in reply.reply:
            self._history.append(f"round {round_no}: planner requests a package: {excerpt}")
            return self._outcome(round_no, reason=package_request(reply.reply))
        if reply.gave_up:
            self._history.append(f"round {round_no}: planner gave up: {excerpt}")
            return self._outcome(round_no, reason=f"Opus (planner) couldn't produce a plan: {excerpt}")
        return None

    def _implement(self, round_no: int) -> PartResult | None:
        """Implementer step (fresh session) + check + real input; None means the planner revises next round."""
        implement_prompt = IMPL_COMMAND.format(day=self.day, part=self.part)
        reply = self._ask(implement_prompt, round_no, planner=False)
        check = subprocess.run(
            [sys.executable, "-m", "tools.check", str(self.day)], cwd=ROOT, capture_output=True, text=True
        )
        real_run = run_part(self.day, self.part, "input.txt", DEFAULT_TIMEOUT)
        answer = real_run.get("ans")
        self._runtime = real_run.get("t", self._runtime)
        package = _requested_package(reply.reply, check.stdout)
        if package:
            request = package[:EXCERPT_CHARS]
            self._history.append(f"round {round_no}: implementer requests a package: {request}")
            return self._outcome(round_no, reason=package_request(package))
        problem = ""
        if reply.gave_up:
            problem = f"The implementer gave up: {reply.reply[:EXCERPT_CHARS]}"
        elif check.returncode != 0 or not answer:
            problem = f"After implementation the check fails: {check.stdout.strip()[:EXCERPT_CHARS]}"
        if problem or answer is None:
            log(f"{self._tag} {problem}")
            self._history.append(f"round {round_no}: {problem}")
            self._plan_prompt = REVISE_AFTER_PROBLEM.format(problem=problem, part=self.part, day=self.day)
            return None
        if not self.submit:
            self._history.append(f"round {round_no}: answer {answer} (dry run, not submitted)")
            return self._outcome(round_no, answer=answer)
        return self._submit_answer(round_no, answer)

    def _submit_answer(self, round_no: int, answer: str) -> PartResult | None:
        """Submit step (waits out rate limits); a wrong answer sends the verdict back to the planner."""
        offline = bool(self._cfg.get("rerun"))
        verdict = aoc_api.submit(self.day, self.part, answer, offline=offline)
        self._submissions += 1
        while verdict.startswith(aoc_api.RATE_LIMITED):
            log(f"{self._tag} {verdict}; sleeping {RATE_LIMIT_SLEEP_S}s")
            time.sleep(RATE_LIMIT_SLEEP_S)
            verdict = aoc_api.submit(self.day, self.part, answer)
        log(f"{self._tag} submitted {answer}: {verdict}")
        action = "checked against the accepted answer" if self._cfg.get("rerun") else "submitted"
        self._history.append(f"round {round_no}: {action} {answer} → {verdict}")
        if verdict in {"right", "already solved"}:
            return self._outcome(round_no, answer=answer)
        if not verdict.startswith("rejected"):
            self._wrong_answers += 1
        self._plan_prompt = REVISE_AFTER_WRONG.format(answer=answer, part=self.part, verdict=verdict)
        return None

    def _outcome(self, round_no: int, *, reason: str = "", answer: str | None = None) -> PartResult:
        """Final result; solved exactly when there is no failure reason."""
        return {
            "ok": not reason,
            "answer": answer,
            "round": round_no,
            "reason": reason,
            "history": self._history,
            "cost": self._cost,
            "tokens": self._tokens,
            "seconds": time.monotonic() - self._started,
            "runtime": self._runtime,
            "turns": self._turns,
            "submissions": self._submissions,
            "runs": self._runs,
        }


def target_day(cfg: notify.AutoConfig) -> int | None:
    """Latest AoC day whose human head start (grace_hours) is over, or None outside the event."""
    grace = dt.timedelta(hours=cfg.get("grace_hours", DEFAULT_GRACE_HOURS))
    head_start_over = dt.datetime.now(AOC_TIMEZONE) - grace
    in_event = head_start_over.month == DECEMBER and head_start_over.day <= cfg.get("last_day", DEFAULT_LAST_DAY)
    return head_start_over.day if in_event else None


def solve_day(day: int, cfg: notify.AutoConfig, *, submit: bool) -> dict[int, PartResult]:
    """Solve part 1 then part 2 (skipping parts already accepted); stop at the first unsolved part."""
    solved = load_answers(day).get("input.txt", {})
    outcomes: dict[int, PartResult] = {}
    for part in (1, 2) if submit else (1,):
        earlier = solved.get(f"p{part}")
        if earlier and submit:
            outcomes[part] = solved_earlier(str(earlier))
            continue
        outcome = PartSolver(day, part, cfg, submit=submit).solve()
        outcomes[part] = outcome
        if not outcome["ok"]:
            log(f"day{day:02d} p{part} STUCK: {outcome['reason']}")
            break
        log(f"day{day:02d} p{part} OK round {outcome['round']}")
    return outcomes


def main() -> None:
    """CLI entry point: aoc-auto [DAY] [--no-submit | --rerun]; exit 1 when a part is stuck."""
    parser = argparse.ArgumentParser(description="Unattended plan → implement → verify → submit → email.")
    parser.add_argument("day", nargs="?", type=int)
    parser.add_argument("--no-submit", action="store_true")
    parser.add_argument("--rerun", action="store_true", help="re-solve a solved day; verify against accepted answers")
    args = parser.parse_args()
    cfg = notify.config()
    cfg["rerun"] = args.rerun
    day = args.day or target_day(cfg)
    if day is None:
        log("outside the event, nothing to do")
        return
    new_day.scaffold(day)
    outcomes = solve_day(day, cfg, submit=not args.no_submit)
    report = DayReport(
        day,
        outcomes,
        cfg,
        dry=args.no_submit,
        tokens=usage.combine(outcome["tokens"] for outcome in outcomes.values()),
    )
    usage.record(day, report.tokens)
    published = report.publish()
    if args.rerun:
        log(f"{report.subject()} | {published}")
    else:
        notify.send(report.subject(), f"{report.body()}\nGitHub: {published}")
    if report.failed_part is not None:
        sys.exit(1)


if __name__ == "__main__":
    main()
