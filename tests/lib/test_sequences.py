"""Unit and property tests for lib/sequences: find_cycle and state_after."""

from __future__ import annotations

from collections.abc import Sequence
from operator import itemgetter

import pytest
from hypothesis import given
from hypothesis import strategies as st

from lib import sequences

RHO_TAIL = 2
RHO_LOOP = 3
RHO_LAST = RHO_TAIL + RHO_LOOP - 1
HUGE_TOTAL = 1_000_000_000_000
MAX_NODES = 8
MAX_TOTAL = 60


def rho_step(state: int) -> int:
    """0 -> 1 -> 2 -> 3 -> 4 -> 2: a tail of RHO_TAIL states, then a loop of RHO_LOOP."""
    return RHO_TAIL if state >= RHO_LAST else state + 1


def counted_rho_step(state: tuple[int, int]) -> tuple[int, int]:
    """rho_step on the first item while the second counts steps, so whole states never repeat."""
    position, steps_taken = state
    return rho_step(position), steps_taken + 1


def walk(successor: Sequence[int], total: int) -> int:
    """Brute force from state 0: apply the step `total` times."""
    state = 0
    for _ in range(total):
        state = successor[state]
    return state


step_functions = st.lists(st.integers(0, MAX_NODES - 1), min_size=MAX_NODES, max_size=MAX_NODES)


@pytest.mark.unit
class TestFindCycle:
    """Cycle detection and the jump to a huge step count."""

    def test_returns_start_and_length(self) -> None:
        """0 -> 1 -> 2 -> 3 -> 4 -> 2: the cycle starts at step 2 and is 3 long."""
        assert sequences.find_cycle(0, rho_step) == (RHO_TAIL, RHO_LOOP)

    def test_key_identifies_states(self) -> None:
        """Whole states never repeat here; the key makes the loop visible."""
        assert sequences.find_cycle((0, 0), counted_rho_step, key=itemgetter(0)) == (RHO_TAIL, RHO_LOOP)

    def test_total_before_the_cycle(self) -> None:
        """A total reached before any repeat is the plain state after that many steps."""
        assert sequences.state_after(0, rho_step, 1) == 1
        assert sequences.state_after(0, rho_step, RHO_LAST) == RHO_LAST

    def test_total_far_beyond_the_cycle(self) -> None:
        """A huge total is folded into the loop."""
        expected = RHO_TAIL + (HUGE_TOTAL - RHO_TAIL) % RHO_LOOP
        assert sequences.state_after(0, rho_step, HUGE_TOTAL) == expected

    def test_key_with_total(self) -> None:
        """The key folds a huge total even though whole states never repeat."""
        position, _ = sequences.state_after((0, 0), counted_rho_step, HUGE_TOTAL, key=itemgetter(0))
        assert position == RHO_TAIL + (HUGE_TOTAL - RHO_TAIL) % RHO_LOOP

    def test_zero_total_is_the_start(self) -> None:
        """Zero steps leave the start state unchanged."""
        assert sequences.state_after(0, rho_step, 0) == 0


@pytest.mark.property
class TestStateAfterProperties:
    """The jump agrees with brute force for generated step functions."""

    @given(step_functions, st.integers(min_value=1, max_value=MAX_TOTAL))
    def test_total_matches_brute_force(self, successor: list[int], total: int) -> None:
        """For any step function on a small domain, the jump equals stepping one by one."""
        assert sequences.state_after(0, successor.__getitem__, total) == walk(successor, total)


@pytest.mark.contract
@pytest.mark.parametrize("span", [(-1, 3), (2, 0)])
def test_cycle_span_needs_both_bounds(span: tuple[int, int]) -> None:
    """A negative start or an empty cycle each break the find_cycle postcondition on their own."""
    assert not sequences.is_cycle_span(span)
