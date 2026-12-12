"""The deal contracts on trace_with and source_from_step."""

import deal
import pytest

from days.day08.solution import solve
from days.day08.solution.spec import PasswordSpec
from days.day08.solution.tracing import (
    is_not_negative,
    position_is_not_negative,
    source_from_step,
    trace_fast,
)

pytestmark = pytest.mark.contract

EXAMPLE_TEXT = "Seed: abcde\nPassword start: 60\nPassword length: 8\n"
EXAMPLE_SPEC = PasswordSpec(seed="abcde", start=60, size=8)
NEGATIVE_SOURCE = -88
LATE_POSITION = 100


def test_parts_run_under_contracts() -> None:
    """The example satisfies both contracts."""
    assert solve.part1(solve.parse(EXAMPLE_TEXT)) == "dceacbed"
    assert solve.part2(solve.parse(EXAMPLE_TEXT)) == "edebcaac"
    assert solve.brute2(EXAMPLE_SPEC) == "edebcaac"


def test_predicates() -> None:
    """The predicates accept zero and reject negatives."""
    assert position_is_not_negative(0)
    assert not position_is_not_negative(-1)
    assert is_not_negative(0)
    assert not is_not_negative(NEGATIVE_SOURCE)


def test_pre_violation() -> None:
    """A negative position is refused."""
    with pytest.raises(deal.PreContractError):
        trace_fast("abcde", -1)


def test_post_violation() -> None:
    """A wrong step makes the source negative."""
    with pytest.raises(deal.PostContractError):
        source_from_step(5, LATE_POSITION, 3)
