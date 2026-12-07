"""Parsing the manual into an undirected adjacency map."""

from collections import defaultdict
from collections.abc import Mapping

import deal

from days.day06.solution.constants import LINE_SEPARATOR, LIST_SEPARATOR
from lib.parsing import lines

type Light = int
type Wiring = Mapping[Light, frozenset[Light]]


def parse_line(line: str) -> tuple[Light, list[Light]]:
    """Split `ID-ID,ID,...` into the head light and its listed targets."""
    head, separator, tail = line.partition(LINE_SEPARATOR)
    if not separator:
        raise ValueError(f"malformed line {line!r}, expected 'ID-ID,ID...'")
    return int(head), [int(target) for target in tail.split(LIST_SEPARATOR)]


def is_symmetric(wiring: Wiring) -> bool:
    """Whether every wire is known from both of its ends."""
    wires = ((light, other) for light, linked in wiring.items() for other in linked)
    return all(light in wiring.get(other, frozenset()) for light, other in wires)


@deal.post(is_symmetric)
def parse_wiring(text: str) -> Wiring:
    """Undirected adjacency map of every light mentioned in the manual."""
    neighbours: defaultdict[Light, set[Light]] = defaultdict(set)
    for line in lines(text):
        head, targets = parse_line(line)
        neighbours[head].update(targets)
        for target in targets:
            neighbours[target].add(head)
    return {light: frozenset(linked) for light, linked in neighbours.items()}
