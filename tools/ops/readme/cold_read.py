"""Cold-read eval: whether a newcomer answers config/cold_read.toml's questions from README.md and CLAUDE.md alone.

usage: advent-of-code-cold-read prompt | score ANSWERS
  prompt         write the reader's instructions (config/prompts/cold_read.md) and the questions, never the
                 expected answers, to settings().readme.cold_read_prompt
  score ANSWERS  score the reader's JSON answers ({"1": "...", ...}); exit 1 below settings().readme.cold_read_pass
The reader is a small model that may read only the prompt and the two documents (.github/workflows/cold-read.yml);
if it finds the answers, people and stronger agents will too.
"""

from __future__ import annotations

import argparse
import json
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass

from config.settings import project_root, prompt, settings
from tools.runtime import exit_with, fail


@dataclass(frozen=True)
class Question:
    """What the reader is asked and the strings a right answer contains."""

    ask: str
    expect: tuple[str, ...]

    def answered_by(self, answer: str) -> bool:
        """Every expected string appears in the answer, ignoring case and backticks."""
        plain = answer.replace("`", "").lower()
        return all(expected.lower() in plain for expected in self.expect)


@dataclass(frozen=True)
class Miss:
    """A question the reader got wrong, numbered from 1."""

    number: int
    question: Question
    answer: str

    def __str__(self) -> str:
        """`Q4 <question> -> answered '...', expected ...`."""
        expected = " + ".join(self.question.expect)
        return f"Q{self.number} {self.question.ask} -> answered {self.answer!r}, expected {expected}"


def questions() -> list[Question]:
    """The questions of settings().readme.cold_read_questions, in order."""
    source = project_root() / settings().readme.cold_read_questions
    listed = tomllib.loads(source.read_text())["questions"]
    return [Question(entry["ask"], tuple(entry["expect"])) for entry in listed]


def numbered_line(numbered: tuple[int, Question]) -> str:
    """`4. <question>` for the reader."""
    number, question = numbered
    return f"{number}. {question.ask}"


def reader_prompt(asked: list[Question]) -> str:
    """The reader's instructions: which documents, the answer file's format and the numbered questions."""
    readme = settings().readme
    documents = " and ".join(readme.checked_documents)
    numbered = "\n".join(map(numbered_line, enumerate(asked, start=1)))
    return prompt("cold_read").format(documents=documents, answers=readme.cold_read_answers, questions=numbered)


def misses(asked: list[Question], answers: Mapping[str, str]) -> list[Miss]:
    """The questions whose answer is missing or lacks an expected string."""
    found: list[Miss] = []
    for number, question in enumerate(asked, start=1):
        answer = str(answers.get(str(number), settings().readme.cold_read_unanswered))
        if not question.answered_by(answer):
            found.append(Miss(number, question, answer))
    return found


def score_report(asked: int, missed: list[Miss]) -> tuple[bool, str]:
    """Whether the score reaches the pass ratio, and the report: score line then one line per miss."""
    right = asked - len(missed)
    ratio = right / asked
    passed = ratio >= settings().readme.cold_read_pass
    head = f"cold read: {right}/{asked} ({ratio:.0%}) {'pass' if passed else 'FAIL'}"
    return passed, "\n".join((head, *map(str, missed)))


def write_prompt() -> None:
    """Write the reader prompt to settings().readme.cold_read_prompt."""
    target = project_root() / settings().readme.cold_read_prompt
    target.write_text(reader_prompt(questions()))
    print(f"wrote {settings().readme.cold_read_prompt}")


def score(answers_file: str) -> None:
    """Score a reader's answers file; exit 1 below the pass ratio."""
    try:
        answers = json.loads((project_root() / answers_file).read_text())
    except (OSError, json.JSONDecodeError) as unreadable:
        fail(f"cold read: no readable answers in {answers_file}: {unreadable}")
    asked = questions()
    passed, report = score_report(len(asked), misses(asked, answers))
    print(report)
    exit_with(0 if passed else 1)


def main() -> None:
    """CLI entry point: `prompt` writes the reader's prompt, `score ANSWERS` scores its answers."""
    parser = argparse.ArgumentParser(prog="advent-of-code-cold-read", description=__doc__, allow_abbrev=False)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("prompt", help="write the reader prompt")
    scoring = actions.add_parser("score", help="score the reader's answers")
    scoring.add_argument("answers", help="the reader's JSON answers file")
    arguments = parser.parse_args()
    if arguments.action == "prompt":
        write_prompt()
        return
    score(arguments.answers)


if __name__ == "__main__":
    main()
