"""Claude Code session transcripts: where they live and the markdown lines kept from each entry.

Kept: the prompt (without slash-command noise), Claude's messages, each tool call (tool + target, lines
written) and whether it succeeded. File contents and tool outputs are dropped.
"""

from __future__ import annotations

import json
from pathlib import Path

from config.settings import project_root, settings


def project_key() -> str:
    """Claude Code's folder name for this project: the root path with every non-alphanumeric character as `-`."""
    root = str(project_root())
    return "".join(char if _is_ascii_alnum(char) else "-" for char in root)


def _is_ascii_alnum(char: str) -> bool:
    return char.isascii() and char.isalnum()


def transcripts_dir() -> Path:
    """Where Claude Code keeps this project's session transcripts."""
    return settings().agent_log.transcripts.expanduser() / project_key()


def _without_caveats(text: str) -> str:
    opener, closer = "<local-command-caveat>", "</local-command-caveat>"
    start = text.find(opener)
    end = text.find(closer, start)
    while start >= 0 and end >= 0:
        after = end + len(closer)
        text = f"{text[:start]} {text[after:]}"
        start = text.find(opener)
        end = text.find(closer, start)
    return text


def _is_command_tag(name: str) -> bool:
    element = name.removeprefix("/")
    suffix = element.removeprefix("command-")
    return element.startswith("command-") and suffix.isascii() and suffix.isalpha() and suffix.islower()


def without_command_noise(text: str) -> str:
    """Drop <local-command-caveat> blocks and <command-…> tags, each replaced by a space."""
    head, *pieces = _without_caveats(text).split("<")
    kept = [head]
    for piece in pieces:
        name, closer, rest = piece.partition(">")
        kept.append(f" {rest}" if closer and _is_command_tag(name) else f"<{piece}")
    return "".join(kept)


def clip(text: str, limit: int) -> str:
    """Whitespace collapsed to single spaces, cut to `limit` characters with an ellipsis."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else f"{flat[:limit]}…"


def _first_argument(arguments: dict[str, object], keys: tuple[str, ...]) -> str:
    present = [key for key in keys if key in arguments]
    return str(arguments[present[0]]) if present else ""


def _tool_call(block: dict[str, object]) -> str:
    tool_input = block.get("input")
    arguments = tool_input if isinstance(tool_input, dict) else {}
    limits = settings().agent_log
    target = _first_argument(arguments, limits.target_keys)
    body = _first_argument(arguments, limits.line_keys)
    written = body.count("\n") + 1 if body else 0
    suffix = f" (+{written} lines)" if written else ""
    return f"- `{block.get('name')}` {clip(target, limits.target_chars)}{suffix}"


def _tool_outcome(block: dict[str, object]) -> str:
    if not block.get("is_error"):
        return "  - ok"
    output = block.get("content")
    text = output if isinstance(output, str) else json.dumps(output)
    first_line = text.strip().splitlines()[0] if text.strip() else "error"
    return f"  - error: {clip(first_line, settings().agent_log.error_chars)}"


def _block_lines(block: dict[str, object]) -> list[str]:
    kind = block.get("type")
    if kind == "text":
        return [clip(str(block.get("text", "")), settings().agent_log.message_chars)]
    if kind == "tool_use":
        return [_tool_call(block)]
    if kind == "tool_result":
        return [_tool_outcome(block)]
    return []


def entry_lines(entry: dict[str, object]) -> list[str]:
    """Markdown for one transcript entry: the user's prompt, or the assistant's text and tool calls."""
    message = entry.get("message")
    payload = message.get("content", "") if isinstance(message, dict) else ""
    if isinstance(payload, str):
        prompt = without_command_noise(payload).strip()
        return [f"**Prompt:** {clip(prompt, settings().agent_log.prompt_chars)}"] if prompt else []
    blocks = payload if isinstance(payload, list) else []
    return [line for block in blocks if isinstance(block, dict) for line in _block_lines(block)]
