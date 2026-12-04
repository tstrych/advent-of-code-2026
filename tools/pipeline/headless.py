"""Headless Claude Code CLI runs with the unattended permissions and rules.

`claude()` runs `claude -p --output-format json` (resuming a session when given) and returns the parts the
runner uses as a ClaudeResult. The allowed tools let an agent read and edit files, run the `uv run aoc-*`
commands, head and wc; installing packages and editing pyproject.toml/uv.lock is denied.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from tools.common import ROOT
from tools.ops import notify
from tools.pipeline import usage

CLAUDE = notify.config().get("claude_bin", str(Path.home() / ".local/bin/claude"))
DEFAULT_BUDGET_USD = 3
DEFAULT_CLAUDE_TIMEOUT_S = 2400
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
    "Bash(uv run aoc-test:*)",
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
NEED_PKG = "NEED PACKAGE:"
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
