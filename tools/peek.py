"""Describe an input WITHOUT dumping it (token-cheap 'dynamic exploration').

peek.py DAY [FILE]     default FILE = input.txt
"""

from __future__ import annotations

import re
import sys
from collections import Counter

from tools.common import input_dir

INT_PATTERN = re.compile(r"-?\d+")
MAX_BLOCKS_SHOWN = 12
SMALL_CHARSET = 40  # fewer distinct chars than this: list them
MAX_CHARSET_SHOWN = 80
MAX_CHAR_COUNTS = 12  # this few distinct chars or less: also count them
MAX_LINE_SHOWN = 120


def describe_lines(lines: list[str]) -> str:
    """Line length range, flagging uniform widths (likely a grid)."""
    lengths = [len(line) for line in lines]
    shortest, longest = min(lengths), max(lengths)
    hint = "  (uniform → grid?)" if shortest == longest else ""
    return f"line length: min {shortest} max {longest}{hint}"


def describe_ints(text: str, lines: list[str]) -> str | None:
    """Integer count/range and the most ints on one line (None if there are none)."""
    numbers = [int(token) for token in INT_PATTERN.findall(text)]
    if not numbers:
        return None
    per_line = max(len(INT_PATTERN.findall(line)) for line in lines)
    return f"ints: count {len(numbers)}, min {min(numbers)}, max {max(numbers)}, per line max {per_line}"


def _charset(chars: Counter[str]) -> str:
    if len(chars) < SMALL_CHARSET:
        return "".join(sorted(chars))[:MAX_CHARSET_SHOWN]
    return f"{len(chars)} distinct"


def describe_chars(text: str) -> list[str]:
    """Charset (or its size) and, when tiny, per-char counts."""
    chars = Counter(char for char in text if char != "\n")
    report = [f"charset: {_charset(chars)}"]
    if len(chars) <= MAX_CHAR_COUNTS:
        report.append(f"char counts: {dict(chars.most_common())}")
    return report


def describe(filename: str, text: str) -> list[str]:
    """All summary lines for one input text."""
    body = text.strip("\n")
    lines = body.split("\n")
    blocks = body.split("\n\n")
    report = [
        f"{filename}: {len(text)} chars, {len(lines)} lines, {len(blocks)} blank-line blocks",
        describe_lines(lines),
    ]
    if len(blocks) > 1:
        block_sizes = [block.count("\n") + 1 for block in blocks]
        report.append(f"block sizes (lines): {block_sizes[:MAX_BLOCKS_SHOWN]}")
    ints_line = describe_ints(text, lines)
    if ints_line is not None:
        report.append(ints_line)
    report.extend(describe_chars(text))
    report.append(f"first line: {lines[0][:MAX_LINE_SHOWN]}")
    report.append(f"last line:  {lines[-1][:MAX_LINE_SHOWN]}")
    return report


def main() -> None:
    """CLI entry point."""
    day = int(sys.argv[1])
    filename = sys.argv[2] if len(sys.argv) > 2 else "input.txt"
    print("\n".join(describe(filename, (input_dir(day) / filename).read_text())))


if __name__ == "__main__":
    main()
