"""Finding blocks and hopping back to the seed."""

from collections.abc import Callable

import pytest

from days.day08.solution import tracing

pytestmark = pytest.mark.unit

POSITIONS_AND_STEPS = (
    (5, 1),
    (6, 2),
    (7, 2),
    (8, 3),
    (10, 3),
    (11, 4),
)
INSIDE_SEED = "position 4 lies inside the seed of size 5"
LARGE_STEP = 10_000_000
FIRST = 59
PASSWORD_POSITIONS = range(FIRST, FIRST + 8)

type Finder = Callable[[int, int], int]
type Tracer = Callable[[str, int], str]


@pytest.mark.parametrize(("position", "step"), POSITIONS_AND_STEPS)
def test_step_of(position: int, step: int) -> None:
    """The walking finder names the step of a position."""
    assert tracing.step_of(5, position) == step


@pytest.mark.parametrize(("position", "step"), POSITIONS_AND_STEPS)
def test_block_step(position: int, step: int) -> None:
    """The closed form names the same steps."""
    assert tracing.block_step(5, position) == step


def test_block_step_edges() -> None:
    """The first block of a one-letter seed and the seed itself."""
    assert tracing.block_step(1, 1) == 1
    with pytest.raises(ValueError, match=INSIDE_SEED):
        tracing.block_step(5, 4)


@pytest.mark.parametrize(("position", "step"), POSITIONS_AND_STEPS)
def test_block_step_by_search(position: int, step: int) -> None:
    """Binary search names the same steps."""
    assert tracing.block_step_by_search(5, position) == step


def test_block_step_by_search_inside_seed() -> None:
    """Binary search rejects a seed position."""
    with pytest.raises(ValueError, match=INSIDE_SEED):
        tracing.block_step_by_search(5, 4)


@pytest.mark.parametrize("find_step", [tracing.block_step, tracing.block_step_by_search])
def test_large_block_boundary(find_step: Finder) -> None:
    """Both finders are exact at a far block boundary."""
    before = 5 + (LARGE_STEP - 1) * LARGE_STEP // 2
    assert find_step(5, before) == LARGE_STEP
    assert find_step(5, before - 1) == LARGE_STEP - 1


@pytest.mark.parametrize(
    ("position", "step", "source"),
    [
        (5, 1, 0),
        (6, 2, 2),
        (7, 2, 1),
        (10, 3, 2),
    ],
)
def test_source_from_step(position: int, step: int, source: int) -> None:
    """A letter points to the mirrored position of its stretch."""
    assert tracing.source_from_step(5, position, step) == source


def test_source_from_step_seed_too_short() -> None:
    """Copying an unwritten letter is rejected."""
    with pytest.raises(ValueError, match="seed too short: position 2 in step 2 copies unwritten 2"):
        tracing.source_from_step(1, 2, 2)


def test_source_from_walked_step() -> None:
    """The step is found before the source."""
    assert tracing.source_from_step(5, 6, tracing.step_of(5, 6)) == 2
    assert tracing.source_from_step(5, 8, tracing.step_of(5, 8)) == 4


def test_trace_with() -> None:
    """A seed position needs no hop, a later one does."""
    assert tracing.trace_with("abcde", 3, tracing.step_of) == "d"
    assert tracing.trace_with("abcde", 6, tracing.block_step) == "c"


@pytest.mark.parametrize("trace", [tracing.trace_letter, tracing.trace_fast, tracing.trace_by_search])
def test_tracers_read_example_password(trace: Tracer) -> None:
    """Every tracer reads the example password."""
    traced = "".join(trace("abcde", position) for position in PASSWORD_POSITIONS)
    assert traced == "dceacbed"


@pytest.mark.parametrize("trace", [tracing.trace_fast, tracing.trace_by_search])
def test_tracers_seed_too_short(trace: Tracer) -> None:
    """A one-letter seed cannot be traced past its first step."""
    with pytest.raises(ValueError, match="seed too short"):
        trace("a", 2)
