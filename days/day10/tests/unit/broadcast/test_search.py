"""Unit tests of the formation search."""

import pytest

from days.conftest import DayFiles
from days.day10.solution.broadcast.search import NoBroadcastError, fewest_broadcasts
from days.day10.solution.region import parse_region
from lib.parsing import blocks

pytestmark = pytest.mark.unit

CORRIDOR_TEXT = "####\n#@S#\n####"
SPLIT_TEXT = "#####\n#@#@#\n#S#S#\n#####"
OPPOSED_TEXT = "#######\n#@S#S@#\n#######"
STAGGER_TEXT = "######\n#@.S##\n####@#\n####S#\n######"
THREE_MAZES_TEXT = (
    "###################\n#@#...#@....#@....#\n#.#.#.#.###.#.#####\n#...#.#.#.#.#.#...#\n"
    "#.#####.#.#.#.#.#.#\n#....S#...#S#...#S#\n###################"
)
THREE_MAZES_BROADCASTS = 21
HAND_CASES = ((CORRIDOR_TEXT, 1), (STAGGER_TEXT, 3), (SPLIT_TEXT, 1))


@pytest.mark.parametrize(("text", "count"), HAND_CASES)
def test_small_regions(text: str, count: int) -> None:
    """Fewest broadcasts worked out by hand."""
    assert fewest_broadcasts(parse_region(text)) == count


def test_three_mazes_region() -> None:
    """A known region of three mazes needs its known number of broadcasts."""
    assert fewest_broadcasts(parse_region(THREE_MAZES_TEXT)) == THREE_MAZES_BROADCASTS


def test_opposed_robots_never_meet_shelters() -> None:
    """An impossible region raises."""
    with pytest.raises(NoBroadcastError, match="can never all be on a shelter"):
        fewest_broadcasts(parse_region(OPPOSED_TEXT))


def test_example_regions(day_files: DayFiles) -> None:
    """Each example region matches the puzzle."""
    regions = blocks(day_files.text("example1.txt"))
    assert [fewest_broadcasts(parse_region(region_text)) for region_text in regions] == [21, 16, 34]
