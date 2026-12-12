"""The headless Claude CLI run: its command line, and how its JSON, a crash or a timeout become a ClaudeRun.

The CLI itself never runs: run_in_root_within is replaced by a stand-in returning a fixed Completed or Expired.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence

import pytest

from config.settings import settings
from lib.records import Record
from tools.pipeline.accounting.usage import ModelUsage
from tools.pipeline.headless import ClaudeRun, NewSession, Resume, claude, claude_command, continued
from tools.process import Completed, Expired
from tools.publishing.agent_log import NoTranscript

pytestmark = pytest.mark.unit

MODEL = "claude-sonnet-5-5"
SESSION_ID = "abc-123"
COST = 0.75
TURNS = 4
OUTPUT_TOKENS = 1200

type Runner = Callable[[Sequence[str], float], Completed | Expired]


def cli_reply() -> dict[str, object]:
    """What `claude -p --output-format json` prints for a finished run."""
    return {
        "result": "  implemented  ",
        "is_error": False,
        "total_cost_usd": COST,
        "session_id": SESSION_ID,
        "num_turns": TURNS,
        "modelUsage": {MODEL: {"outputTokens": OUTPUT_TOKENS, "costUSD": COST}},
    }


class Finished(Record):
    """A stand-in for run_in_root_within whose command ends with exit status 0 and this output."""

    stdout: str
    stderr: str = ""

    def __call__(self, command: Sequence[str], _timeout_s: float) -> Completed:
        """The command, run to its end."""
        return Completed(command=tuple(command), status=0, stdout=self.stdout, stderr=self.stderr)


def claude_expired(command: Sequence[str], timeout_s: float) -> Expired:
    """A stand-in for run_in_root_within whose command hits its time limit."""
    return Expired(command=tuple(command), timeout_s=timeout_s)


def run_claude(monkeypatch: pytest.MonkeyPatch, runner: Runner) -> ClaudeRun:
    """headless.claude with `runner` in place of the subprocess."""
    monkeypatch.setattr("tools.pipeline.headless.run_in_root_within", runner)
    return claude("/impl 3 1", NewSession(), MODEL, settings().pipeline)


def test_cli_json_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reply (stripped), cost, session, turns and per-model tokens come from the CLI's JSON object."""
    run = run_claude(monkeypatch, Finished(stdout=json.dumps(cli_reply())))
    expected_tokens = {MODEL: ModelUsage(output_tokens=OUTPUT_TOKENS, cost_usd=COST)}
    expected = ClaudeRun(
        reply="implemented", cost_usd=COST, session=Resume(session_id=SESSION_ID), turns=TURNS, tokens=expected_tokens
    )
    assert run == expected
    assert run.transcript_id == SESSION_ID
    assert not run.gave_up


def test_timeout_is_an_error_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """A CLI killed at its time limit gives up without a session."""
    run = run_claude(monkeypatch, claude_expired)
    assert run == ClaudeRun(reply="claude timed out", is_error=True)
    assert run.gave_up
    assert run.transcript_id == NoTranscript()


def test_non_json_output_keeps_the_error_tail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A crashed CLI (no JSON on stdout) gives up, quoting the tail of stderr."""
    tail_chars = settings().pipeline.claude_error_tail_chars
    padding = "x" * tail_chars
    stderr = f"{padding}Error: credit balance too low"
    run = run_claude(monkeypatch, Finished(stdout="not json", stderr=stderr))
    assert run.is_error
    assert run.reply.endswith("credit balance too low")
    assert len(run.reply) == tail_chars


def test_json_that_is_no_object_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A JSON array on stdout (and nothing on stderr) is a failed run quoting stdout."""
    run = run_claude(monkeypatch, Finished(stdout="[1, 2]"))
    assert run == ClaudeRun(reply="[1, 2]", is_error=True)


def test_odd_json_fields_fall_back() -> None:
    """Missing or mistyped fields give an empty reply, no cost, a new session and no turns."""
    odd: dict[str, object] = {
        "result": None,
        "total_cost_usd": "free",
        "session_id": "",
        "num_turns": "many",
        "is_error": 1,
    }
    assert ClaudeRun.from_json(odd) == ClaudeRun(reply="", is_error=True)


def test_stuck_reply_gives_up() -> None:
    """A reply starting with STUCK counts as giving up even without a CLI error."""
    assert ClaudeRun(reply="STUCK: plan is wrong").gave_up


def test_command_resumes_only_a_known_session() -> None:
    """--resume is added for a Resume session and absent for a new one; model and budget are always set."""
    pipeline = settings().pipeline
    fresh = claude_command("/day 3", NewSession(), MODEL, pipeline)
    resumed = claude_command("/day 3", Resume(session_id=SESSION_ID), MODEL, pipeline)
    assert "--resume" not in fresh
    assert resumed[-2:] == ["--resume", SESSION_ID]
    assert fresh[fresh.index("--model") + 1] == MODEL
    assert fresh[fresh.index("--max-budget-usd") + 1] == str(pipeline.budget_usd)
    assert fresh[1:3] == ["-p", "/day 3"]


def test_continued_keeps_the_last_known_session() -> None:
    """A run that left no session does not lose the conversation to resume."""
    previous = Resume(session_id=SESSION_ID)
    assert continued(previous, NewSession()) == previous
    assert continued(previous, Resume(session_id="newer")) == Resume(session_id="newer")
