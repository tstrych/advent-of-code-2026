"""Headless Claude Code CLI runs with the unattended permissions and rules.

`claude()` runs `claude -p --output-format json` (resuming a session when given) and returns the parts the
runner uses as a ClaudeResult. The allowed and denied tools come from `settings().pipeline`: an agent may read
and edit files, run the `uv run aoc-*` commands, head and wc; installing packages and editing
pyproject.toml/uv.lock is denied. The appended system prompt is config/prompts/rules.md.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

from config.sections.automation import PipelineSettings
from config.settings import project_root, prompt
from tools.pipeline import usage


@dataclass(frozen=True)
class NewSession:
    """Start a fresh conversation (or: the run left no session to resume)."""


@dataclass(frozen=True)
class Resume:
    """Continue the conversation `session_id`."""

    session_id: str


type Session = NewSession | Resume


def continued(previous: Session, latest: Session) -> Session:
    """The session to resume next: the latest run's, or the previous one when that run left none."""
    return latest if isinstance(latest, Resume) else previous


@dataclass(frozen=True)
class ClaudeResult:
    """What the runner uses from `claude -p --output-format json`; `session` is how to continue it."""

    reply: str = ""
    is_error: bool = False
    cost_usd: float = 0
    session: Session = field(default_factory=NewSession)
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
            session=Resume(session_id) if isinstance(session_id, str) and session_id else NewSession(),
            turns=turns if isinstance(turns, int) else 0,
            tokens=usage.from_cli_output(output),
        )

    @property
    def session_id(self) -> str:
        """The run's session id for the agent log, "" when it left no session."""
        return self.session.session_id if isinstance(self.session, Resume) else ""

    @property
    def gave_up(self) -> bool:
        """The run failed or the model replied STUCK."""
        return self.is_error or self.reply.startswith("STUCK")


def _command(instruction: str, session: Session, model: str, pipeline: PipelineSettings) -> list[str]:
    """The CLI invocation: model, budget, permissions, the unattended rules and an optional resumed session."""
    command = [str(pipeline.claude_bin.expanduser()), "-p", instruction, "--output-format", "json"]
    command += ["--model", model, "--max-budget-usd", str(pipeline.budget_usd)]
    command += ["--permission-mode", "acceptEdits", "--allowedTools", *pipeline.allowed_tools]
    command += ["--disallowedTools", *pipeline.denied_tools, "--append-system-prompt", prompt("rules")]
    if isinstance(session, Resume):
        command += ["--resume", session.session_id]
    return command


def _json_object(stdout: str) -> dict[str, object]:
    """The CLI's JSON object; ValueError when stdout is not JSON, TypeError when it is not an object."""
    output = json.loads(stdout)
    if not isinstance(output, dict):
        raise TypeError(f"expected a JSON object from claude, got {type(output).__name__}")
    return output


def claude(instruction: str, session: Session, model: str, pipeline: PipelineSettings) -> ClaudeResult:
    """Run the Claude Code CLI headless with the unattended permissions, in a new or a resumed session."""
    command = _command(instruction, session, model, pipeline)
    try:
        completed = subprocess.run(
            command, cwd=project_root(), capture_output=True, text=True, timeout=pipeline.claude_timeout_s, check=False
        )
    except subprocess.TimeoutExpired:
        return ClaudeResult(reply="claude timed out", is_error=True)
    try:
        return ClaudeResult.from_json(_json_object(completed.stdout))
    except ValueError, TypeError:
        failure = completed.stderr or completed.stdout
        return ClaudeResult(reply=failure[-pipeline.claude_error_tail_chars :], is_error=True)
