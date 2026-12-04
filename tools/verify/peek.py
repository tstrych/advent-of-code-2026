"""Describe an input WITHOUT dumping it (token-cheap 'dynamic exploration').

peek.py DAY [FILE]     default FILE = input.txt
"""

from __future__ import annotations

import argparse
import string
from collections import Counter
from itertools import groupby

from config.settings import settings
from tools.common import input_dir


def signed_ints(text: str) -> list[int]:
    """Every run of digits as an integer, negative when a `-` directly precedes it."""
    numbers: list[int] = []
    position = 0
    for is_digit_run, run in groupby(text, key=string.digits.__contains__):
        chunk = "".join(run)
        if is_digit_run:
            sign = -1 if text[position - 1 : position] == "-" else 1
            numbers.append(sign * int(chunk))
        position += len(chunk)
    return numbers


def describe_lines(lines: list[str]) -> str:
    """Line length range, flagging uniform widths (likely a grid)."""
    lengths = [len(line) for line in lines]
    shortest, longest = min(lengths), max(lengths)
    hint = "  (uniform → grid?)" if shortest == longest else ""
    return f"line length: min {shortest} max {longest}{hint}"


def describe_ints(text: str, lines: list[str]) -> str:
    """Integer count/range and the most ints on one line ("" if there are none)."""
    numbers = signed_ints(text)
    if not numbers:
        return ""
    per_line = max(len(signed_ints(line)) for line in lines)
    return f"ints: count {len(numbers)}, min {min(numbers)}, max {max(numbers)}, per line max {per_line}"


def _charset(chars: Counter[str]) -> str:
    caps = settings().verify
    if len(chars) < caps.peek_listed_charset_limit:
        return "".join(sorted(chars))[: caps.peek_max_charset]
    return f"{len(chars)} distinct"


def describe_chars(text: str) -> list[str]:
    """Charset (listed below the listing limit, else its size); per-char counts for few distinct chars."""
    chars = Counter(char for char in text if char != "\n")
    report = [f"charset: {_charset(chars)}"]
    if len(chars) <= settings().verify.peek_max_char_counts:
        report.append(f"char counts: {dict(chars.most_common())}")
    return report


def describe(filename: str, text: str) -> list[str]:
    """All summary lines for one input text."""
    caps = settings().verify
    body = text.strip("\n")
    lines = body.split("\n")
    blocks = body.split("\n\n")
    report = [
        f"{filename}: {len(text)} chars, {len(lines)} lines, {len(blocks)} blank-line blocks",
        describe_lines(lines),
    ]
    if len(blocks) > 1:
        block_sizes = [block.count("\n") + 1 for block in blocks]
        report.append(f"block sizes (lines): {block_sizes[: caps.peek_max_blocks]}")
    ints_line = describe_ints(text, lines)
    if ints_line:
        report.append(ints_line)
    report.extend(describe_chars(text))
    report.append(f"first line: {lines[0][: caps.peek_max_line]}")
    report.append(f"last line:  {lines[-1][: caps.peek_max_line]}")
    return report


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("day", type=int)
    parser.add_argument("file", nargs="?", default=settings().paths.input_file)
    args = parser.parse_args()
    text = (input_dir(args.day) / args.file).read_text()
    print("\n".join(describe(args.file, text)))


if __name__ == "__main__":
    main()
