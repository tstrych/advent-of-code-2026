"""A plan's `## Vocabulary` lists the day's words; a missing, empty or repeating one is sent back to the planner."""

from __future__ import annotations

import pytest

from tools.pipeline.solving.vocabulary import vocabulary_problems, vocabulary_words

pytestmark = pytest.mark.unit

WORDS = """# Day 06 plan

## Vocabulary
- `wire`: an undirected link between two lights (`Wire`); not: edge.
- `side_span`: the distance between adjacent corners.
  Continuation lines are part of the entry above.

## File structure
- `solution/solve.py`: entry point.
"""


def test_words_are_read_up_to_the_next_section() -> None:
    """Only the vocabulary's entries count, not the bullets of later sections."""
    assert vocabulary_words(WORDS) == ["wire", "side_span"]


def test_a_complete_vocabulary_has_no_problems() -> None:
    """Distinct words: nothing to fix."""
    assert vocabulary_problems(WORDS) == []


def test_a_plan_without_vocabulary_is_named() -> None:
    """No section at all: the planner is told the entry format."""
    problems = vocabulary_problems("# Day 06 plan\n\n## File structure\n- `solution/solve.py`: entry point.\n")
    assert len(problems) == 1
    assert "has no `## Vocabulary` entries" in problems[0]


def test_an_empty_vocabulary_is_named() -> None:
    """A heading without entries fixes no words."""
    assert "has no `## Vocabulary` entries" in vocabulary_problems("## Vocabulary\n\n## Part 1\n")[0]


def test_a_word_listed_twice_is_named() -> None:
    """One word for two concepts shows as the same word listed twice, whatever its case."""
    plan = "## Vocabulary\n- `edge`: a wire\n- `Edge`: a side's distance\n- `light`: a node\n"
    assert vocabulary_problems(plan) == ["`## Vocabulary` lists `edge` 2 times"]
