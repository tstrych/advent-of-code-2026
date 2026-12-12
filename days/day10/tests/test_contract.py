"""Contract tests of the bound's preconditions."""

import deal
import pytest

from days.conftest import DayFiles
from days.day10.solution import solve
from days.day10.solution.broadcast.bound import Estimate, group_bound, is_covered, is_small_group
from days.day10.solution.broadcast.maze import mazes_of
from days.day10.solution.region import Region, parse_region
from lib.parsing import blocks

pytestmark = pytest.mark.contract

STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
EXAMPLE_PART1 = 48384
EXAMPLE_PART2 = 11424


def _first_region(day_files: DayFiles) -> Region:
    return parse_region(blocks(day_files.text("example1.txt"))[0])


def test_answers_with_contracts_on(day_files: DayFiles) -> None:
    """Valid calls pass every precondition."""
    puzzle = solve.parse(day_files.text("example1.txt"))
    assert solve.part1(puzzle) == EXAMPLE_PART1
    assert solve.part2(puzzle) == EXAMPLE_PART2


def test_stagger_with_contracts_on() -> None:
    """A literal region passes too."""
    assert solve.part2(solve.parse(STAGGER_TEXT)) == 3


def test_small_group_predicate(day_files: DayFiles) -> None:
    """Two mazes are small, three are not."""
    assert is_small_group(mazes_of(parse_region(STAGGER_TEXT)))
    assert not is_small_group(mazes_of(_first_region(day_files)))


def test_covered_predicate() -> None:
    """Coverage follows the bounds."""
    estimate = Estimate(groups=((0,),), bounds=({(1,): 0},))
    assert is_covered(estimate, (1,))
    assert not is_covered(estimate, (0,))


def test_large_group_is_refused(day_files: DayFiles) -> None:
    """Three mazes violate the precondition."""
    mazes = mazes_of(_first_region(day_files))
    with pytest.raises(deal.PreContractError):
        group_bound(mazes)


def test_uncovered_formation_is_refused() -> None:
    """Asking about a dead formation violates the precondition."""
    estimate = Estimate(groups=((0,),), bounds=({(1,): 0},))
    with pytest.raises(deal.PreContractError):
        estimate.of((0,))
