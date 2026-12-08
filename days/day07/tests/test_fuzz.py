"""Parsing yields instructions or ValueError, nothing else."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day07.solution import solve
from days.day07.solution.locations.instructions import Fixed, Midpoint, Offset

pytestmark = pytest.mark.fuzz

RUNS = 50
NEAR_SIZE = 60
ANY_SIZE = 40
ALPHABET = "ABXSHOVEL isatfrombetweend+-0123456789,\n"
WORDS = (
    "A",
    "X",
    "is",
    "at",
    "from",
    "between",
    "and",
    "+1,-1",
    "1,2",
    "1,2,3",
    "q",
)
CHOSEN = st.sampled_from(WORDS)
WORD_LINES = st.lists(CHOSEN, min_size=1, max_size=7).map(" ".join)
TEXTS = st.lists(WORD_LINES, min_size=1, max_size=5).map("\n".join)


def _check_parse(text: str) -> None:
    try:
        puzzle = solve.parse(text)
    except ValueError:
        return
    assert isinstance(puzzle, tuple)
    kinds = (Fixed, Offset, Midpoint)
    assert all(isinstance(instruction, kinds) for instruction in puzzle)


@settings(max_examples=RUNS)
@given(text=st.text(alphabet=ALPHABET, max_size=NEAR_SIZE))
def test_parse_near_alphabet(text: str) -> None:
    """Text from the puzzle's characters is handled."""
    _check_parse(text)


@settings(max_examples=RUNS)
@given(text=st.text(max_size=ANY_SIZE))
def test_parse_any_text(text: str) -> None:
    """Any unicode text is handled."""
    _check_parse(text)


@settings(max_examples=RUNS)
@given(text=TEXTS)
def test_parse_word_shaped(text: str) -> None:
    """Word-shaped lines are handled."""
    _check_parse(text)
