"""Forward extension of the letters."""

import pytest

from days.day08.solution.extension import extend

pytestmark = pytest.mark.unit

THREE_STEPS = 11
REACHING = 61
FIRST = 59
PASSWORD_SLICE = slice(FIRST, FIRST + 8)


def test_extend_three_steps() -> None:
    """Three steps of the example seed."""
    assert extend("abcde", THREE_STEPS) == "abcdeacbedc"


@pytest.mark.parametrize("minimum", [2, 0])
def test_extend_nothing_to_do(minimum: int) -> None:
    """A long enough seed is returned unchanged."""
    assert extend("ab", minimum) == "ab"


@pytest.mark.parametrize(("minimum", "letters"), [(6, "abaabbaa"), (12, "abaabbaaabba")])
def test_extend_overshoots_to_a_whole_step(minimum: int, letters: str) -> None:
    """The last step is appended in full."""
    assert extend("ab", minimum) == letters


def test_extend_seed_too_short() -> None:
    """A one-letter seed cannot do the second step."""
    with pytest.raises(ValueError, match="seed too short for step 2: only 2 letters"):
        extend("a", 3)


def test_extend_example_password() -> None:
    """The example's sixtieth letter and password."""
    sixty = extend("abcde", 60)
    assert len(sixty) == 60
    assert sixty.endswith("d")
    assert extend("abcde", REACHING)[PASSWORD_SLICE] == "dceacbed"
