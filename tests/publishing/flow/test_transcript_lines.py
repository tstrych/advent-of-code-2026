"""Each transcript entry becomes a few markdown lines: prompts, messages, tool calls and their outcome, no contents."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import settings
from tools.publishing import transcripts

pytestmark = pytest.mark.unit

WRITTEN = "line one\nline two\nline three"
SOLVE_FILE = "days/day05/solution/solve.py"
CONTENT_KEY = "content"
KIND_KEY = "type"


def prompt_entry(text: str) -> dict[str, object]:
    """A user entry holding a plain-text prompt."""
    return {KIND_KEY: "user", "message": {CONTENT_KEY: text}}


def assistant(*blocks: object) -> dict[str, object]:
    """An assistant entry whose message holds these content blocks."""
    return {KIND_KEY: "assistant", "message": {CONTENT_KEY: list(blocks)}}


def tool_use(name: str, arguments: dict[str, str]) -> dict[str, object]:
    """A tool call block."""
    return {KIND_KEY: "tool_use", "name": name, "input": arguments}


def tool_result(output: object, *, is_error: bool) -> dict[str, object]:
    """A tool result block."""
    return {KIND_KEY: "tool_result", "is_error": is_error, CONTENT_KEY: output}


def test_prompt_loses_command_noise() -> None:
    """A slash command's caveat and tags are dropped; what is left is the prompt."""
    noisy = "<local-command-caveat>ignore me</local-command-caveat><command-name>/day</command-name> 5"
    assert transcripts.entry_lines(prompt_entry(noisy)) == ["**Prompt:** /day 5"]


def test_noise_or_no_message_is_silent() -> None:
    """Pure noise and an entry without a message add no lines."""
    assert not transcripts.entry_lines(prompt_entry("<command-name></command-name>"))
    assert not transcripts.entry_lines({KIND_KEY: "summary"})


def test_tool_call_names_target_and_lines_written() -> None:
    """A Write shows the tool, its file and how many lines it wrote, never the content itself."""
    call = tool_use("Write", {"file_path": SOLVE_FILE, CONTENT_KEY: WRITTEN})
    assert transcripts.entry_lines(assistant(call)) == [f"- `Write` {SOLVE_FILE} (+3 lines)"]


def test_tool_call_without_arguments() -> None:
    """A call with no known argument shows only the tool name."""
    assert transcripts.entry_lines(assistant(tool_use("Glob", {}))) == ["- `Glob` "]


def test_long_messages_are_clipped() -> None:
    """Claude's text is flattened to one line and clipped to the configured length with an ellipsis."""
    limit = settings().agent_log.message_chars
    lines = transcripts.entry_lines(assistant({KIND_KEY: "text", "text": "word\n" * limit}))
    assert lines[0].endswith("…")
    assert len(lines[0]) == limit + 1
    assert "\n" not in lines[0]


def test_outcomes_say_ok_or_the_first_error_line() -> None:
    """A result is "ok", or the first line of its error, whether the error is text, structured or empty."""
    structured = [{KIND_KEY: "text", "text": "boom"}]
    blocks = (
        tool_result("file contents never shown", is_error=False),
        tool_result("Exit code 1\ntraceback", is_error=True),
        tool_result(structured, is_error=True),
        tool_result("   ", is_error=True),
    )
    assert transcripts.entry_lines(assistant(*blocks)) == [
        "  - ok",
        "  - error: Exit code 1",
        f"  - error: {json.dumps(structured)}",
        "  - error: error",
    ]


def test_unknown_blocks_are_skipped() -> None:
    """Thinking blocks, unknown kinds and non-object blocks add no lines."""
    assert not transcripts.entry_lines(assistant({KIND_KEY: "thinking", "thinking": "hm"}, "stray text", 3))


def test_project_key_is_the_root_with_dashes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Claude Code's folder name replaces every non-ASCII-alphanumeric character of the root path with a dash."""
    monkeypatch.setattr(transcripts, "project_root", lambda: Path("/srv/build/advent_of_code_2026.é"))
    assert transcripts.project_key() == "-srv-build-advent-of-code-2026--"
