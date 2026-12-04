"""A day's folders and files: days/dayNN/{input,solution,output}, and answers.json.

answers.json maps each input file to its expected answers per part:
{"example1.txt": {"p1": ..., "p2": ...}, "input.txt": {...}}. A JSON null means "no expected answer" and is
dropped on load, so Python code only ever sees int or str answers.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypeIs

from config.settings import project_root, settings

type Answer = str | int
type PartAnswers = dict[str, Answer]
type Answers = dict[str, PartAnswers]


class AnswersFormatError(ValueError):
    """answers.json does not have the shape {file: {part: answer}}."""


def day_dir(day: int | str) -> Path:
    """Folder of one day, e.g. days/day05 (holds input/, solution/, output/)."""
    return project_root() / settings().paths.days / f"day{int(day):02d}"


def input_dir(day: int | str) -> Path:
    """Private puzzle material: puzzle.md, input.txt, example*.txt (git-ignored)."""
    return day_dir(day) / "input"


def solution_dir(day: int | str) -> Path:
    """The day's Python package: solve.py (parse/part1/part2) plus any helper modules."""
    return day_dir(day) / "solution"


def output_dir(day: int | str) -> Path:
    """What the agents and tools produced: PLAN.md, AGENT_LOG.md, answers, attempts, emails/."""
    return day_dir(day) / "output"


def solution_module(day: int | str, name: str = "solve") -> str:
    """Import path of a module in the day's solution package."""
    return f"days.day{int(day):02d}.solution.{name}"


def load_answers(day: int | str) -> Answers:
    """Expected answers per file and part (empty when the day has none yet); checks the JSON shape."""
    answers_path = output_dir(day) / settings().paths.answers_file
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


def save_answers(day: int | str, answers: Answers) -> None:
    """Write answers.json (pretty, trailing newline)."""
    serialized = json.dumps(answers, indent=2)
    output_dir(day).mkdir(parents=True, exist_ok=True)
    (output_dir(day) / settings().paths.answers_file).write_text(f"{serialized}\n")
