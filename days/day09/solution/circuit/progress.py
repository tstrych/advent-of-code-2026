"""Part 2's search record: decided links and the paths they form."""

from collections import deque
from dataclasses import dataclass, field

from days.day09.solution.traces.board import Board
from days.day09.solution.traces.linking import Link, starting_links
from lib.grid import Point


class BrokenCircuitError(ValueError):
    """The decided links can no longer form one circuit."""


@dataclass
class Progress:
    """Decided links, path partners and the cells waiting to be settled."""

    links: dict[Link, bool]
    partners: dict[Point, Point]
    connected_count: int
    goal: int
    pending: deque[Point] = field(default_factory=deque)

    def copy(self) -> Progress:
        """An independent record with nothing pending."""
        return Progress(dict(self.links), dict(self.partners), self.connected_count, self.goal)


def _join(progress: Progress, link: Link) -> None:
    first, second = link
    end_a = progress.partners.get(first, first)
    end_b = progress.partners.get(second, second)
    if end_a == second:
        if progress.connected_count + 1 != progress.goal:
            raise BrokenCircuitError(f"subloop at {link}")
        progress.connected_count += 1
        return
    progress.connected_count += 1
    progress.partners.pop(first, first)
    progress.partners.pop(second, second)
    progress.partners[end_a] = end_b
    progress.partners[end_b] = end_a
    progress.pending.extend((end_a, end_b))


def assign(progress: Progress, link: Link, *, connected: bool) -> None:
    """Decide `link`; BrokenCircuitError on a contradiction or a subloop."""
    if progress.links.get(link, connected) != connected:
        raise BrokenCircuitError(f"link {link} was already decided the other way")
    if link in progress.links:
        return
    progress.links[link] = connected
    progress.pending.extend(link)
    if connected:
        _join(progress, link)


def starting_progress(board: Board) -> Progress:
    """The record holding the links of edges, obstructions and given traces."""
    traceable_cells = tuple(board.traceable_cells())
    progress = Progress({}, {}, 0, len(traceable_cells))
    for link, connected in starting_links(board).items():
        assign(progress, link, connected=connected)
    progress.pending.extend(traceable_cells)
    return progress
