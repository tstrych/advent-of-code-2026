"""answers.json: the expected answers of a day, per input file and part.

answers.json maps each input file to its expected answers per part:
{"example1.txt": {"p1": ..., "p2": ...}, "input.txt": {...}}. A JSON null means "no expected answer" and is
dropped on load, so Python code only ever sees int or str answers.
"""

from __future__ import annotations

import json
from enum import IntEnum
from pathlib import Path
from typing import TypeIs

from lib.answer import Answer
from tools.day_files import output_dir, output_files

type PartAnswers = dict[str, Answer]
type Answers = dict[str, PartAnswers]


class PartKeyError(ValueError):
    """Text that names no puzzle part: neither `1`/`2` nor the answers.json keys `p1`/`p2`."""


class Part(IntEnum):
    """A puzzle part; answers.json keys it as `p1` / `p2`, the CLIs and attempts.json as 1 / 2."""

    ONE = 1
    TWO = 2

    @property
    def key(self) -> str:
        """The answers.json key: p1 or p2."""
        return f"p{self.value}"

    @classmethod
    def from_text(cls, text: str) -> Part:
        """`1`, `2`, `p1` or `p2`; PartKeyError naming the text otherwise."""
        number = text.removeprefix("p")
        if not number.isdecimal() or int(number) not in cls:
            raise PartKeyError(f"part {text!r}: expected one of 1, 2, p1, p2")
        return cls(int(number))


class AnswersFormatError(ValueError):
    """answers.json does not have the shape {file: {part: answer}}."""


def load_answers(day: int) -> Answers:
    """Expected answers per file and part (empty when the day has none yet); checks the JSON shape."""
    answers_path = output_files(day).answers
    if not answers_path.exists():
        return {}
    raw = json.loads(answers_path.read_text())
    if not isinstance(raw, dict):
        raise AnswersFormatError(f"{answers_path}: expected an object of files, got {raw!r}")
    answers: Answers = {}
    for filename, parts in raw.items():
        if not isinstance(parts, dict):
            raise AnswersFormatError(f"{answers_path}: {filename} should map parts to answers, got {parts!r}")
        answers[str(filename)] = _typed_parts(answers_path, str(filename), parts)
    return answers


def _is_answer(candidate: object) -> TypeIs[Answer]:
    return isinstance(candidate, str | int)


def _typed_parts(answers_path: Path, filename: str, parts: dict[str, object]) -> PartAnswers:
    """The int/str answers of one file; JSON nulls (no expectation) are dropped."""
    known = {part: answer for part, answer in parts.items() if answer is not None}
    typed_parts: PartAnswers = {part: answer for part, answer in known.items() if _is_answer(answer)}
    if len(typed_parts) != len(known):
        raise AnswersFormatError(f"{answers_path}: {filename} answers must be strings, integers or null")
    return typed_parts


def save_answers(day: int, answers: Answers) -> None:
    """Write answers.json (pretty, trailing newline)."""
    serialized = json.dumps(answers, indent=2)
    output_dir(day).mkdir(parents=True, exist_ok=True)
    output_files(day).answers.write_text(f"{serialized}\n")
