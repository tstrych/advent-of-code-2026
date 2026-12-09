"""Parsing arbitrary text gives a spec or a ValueError."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from days.day08.solution import solve
from days.day08.solution.spec import PasswordSpec

pytestmark = pytest.mark.fuzz

EXAMPLES = 50
FORMAT_SIZE = 60
ANY_SIZE = 40
LABELS = st.sampled_from(["Seed", "Password start", "Password length", "Junk"])
LABEL_TEXTS = st.sampled_from(["ab", "abcde", "", "0", "1", "-5", "60", "x", "aB"])
LABELLED_LINES = st.tuples(LABELS, LABEL_TEXTS).map(": ".join)


def _parses_or_rejects(text: str) -> None:
    try:
        spec = solve.parse(text)
    except ValueError:
        return
    assert isinstance(spec, PasswordSpec)


@settings(max_examples=EXAMPLES)
@given(text=st.text(alphabet="SedPaswordstarlngh:0123456789-abcXYZ \n", max_size=FORMAT_SIZE))
def test_near_format_text(text: str) -> None:
    """Text from the format's characters."""
    _parses_or_rejects(text)


@settings(max_examples=EXAMPLES)
@given(text=st.text(max_size=ANY_SIZE))
def test_any_text(text: str) -> None:
    """Any unicode text."""
    _parses_or_rejects(text)


@settings(max_examples=EXAMPLES)
@given(text=st.lists(LABELLED_LINES, max_size=5).map("\n".join))
def test_labelled_lines(text: str) -> None:
    """Line-shaped text reaching every check."""
    _parses_or_rejects(text)
