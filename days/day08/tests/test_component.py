"""The spec and tracing as whole modules."""

import random

import pytest

from days.day08.solution.constants import START_OFFSET
from days.day08.solution.extension import extend
from days.day08.solution.spec import parse_password_spec, random_text
from days.day08.solution.tracing import trace_by_search, trace_fast, trace_letter

pytestmark = pytest.mark.component

GENERATED = 20
SEED_SIZE_MIN = 2
SEED_SIZE_MAX = 6
START_MAX = 80
SIZE_MAX = 10
NEAR = 500
FAR = 100
FIRST = 59
PASSWORD_SLICE = slice(FIRST, FIRST + 8)
REACHING = 61
REACHED = 71


def test_generated_specs_are_in_range() -> None:
    """Generated texts parse into small specs."""
    for number in range(GENERATED):
        spec = parse_password_spec(random_text(random.Random(number)))
        assert set(spec.seed) <= set("abcde")
        assert SEED_SIZE_MIN <= len(spec.seed) <= SEED_SIZE_MAX
        assert 1 <= spec.start <= START_MAX
        assert 1 <= spec.size <= SIZE_MAX


@pytest.mark.parametrize("seed", ["ab", "abcde", "qwerty"])
def test_tracers_match_extension(seed: str) -> None:
    """Every tracer agrees with the extended letters."""
    letters = extend(seed, NEAR)[:NEAR]
    for trace in (trace_letter, trace_fast, trace_by_search):
        assert "".join(trace(seed, position) for position in range(NEAR)) == letters


def test_tracers_agree_far_away() -> None:
    """The two fast tracers agree beyond the offset."""
    positions = range(START_OFFSET, START_OFFSET + FAR)
    traced = [trace_fast("abcde", position) for position in positions]
    assert traced == [trace_by_search("abcde", position) for position in positions]
    assert "".join(traced[PASSWORD_SLICE]) == "edebcaac"


def test_extension_of_example() -> None:
    """The step that reaches the password."""
    letters = extend("abcde", REACHING)
    assert len(letters) == REACHED
    assert letters[PASSWORD_SLICE] == "dceacbed"
    assert letters.endswith("eacc")
