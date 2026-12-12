"""Part 2: propagate, and guess only when propagation stalls."""

from collections.abc import Iterator
from contextlib import suppress
from itertools import chain, islice

from days.day09.solution.circuit.progress import BrokenCircuitError, Progress, assign, starting_progress
from days.day09.solution.traces.board import Board
from days.day09.solution.traces.linking import Link, deduced_shapes, forced_links, links_around
from days.day09.solution.traces.shapes import Shape
from lib.grid import Point


def _forbid_subloop(progress: Progress, cell: Point) -> None:
    around = links_around(cell).values()
    has_one_connected_link = sum(progress.links.get(link, False) for link in around) == 1
    if not has_one_connected_link or progress.connected_count + 1 >= progress.goal:
        return
    other = progress.partners[cell]
    closing = min(cell, other), max(cell, other)
    if closing in around and closing not in progress.links:
        assign(progress, closing, connected=False)


def settle(board: Board, progress: Progress, cell: Point) -> None:
    """Apply the two-sides rule, else the subloop rule, to one cell."""
    if not board.traceable(cell):
        return
    forced = forced_links(progress.links, cell)
    if not forced:
        _forbid_subloop(progress, cell)
    for link, connected in forced.items():
        assign(progress, link, connected=connected)


def run(board: Board, progress: Progress) -> None:
    """Settle cells until none is pending."""
    while progress.pending:
        settle(board, progress, progress.pending.popleft())


def _undecided_links(board: Board, progress: Progress) -> Iterator[Link]:
    for cell in chain(progress.partners, board.cells()):
        if board.traceable(cell):
            yield from (link for link in links_around(cell).values() if link not in progress.links)


def has_undecided(board: Board, progress: Progress) -> bool:
    """Whether some link still waits for a guess."""
    return any(_undecided_links(board, progress))


def undecided_link(board: Board, progress: Progress) -> Link:
    """A link to guess, preferably at the end of a path; LookupError if there is none."""
    first_links = tuple(islice(_undecided_links(board, progress), 1))
    if not first_links:
        raise LookupError(f"every link is decided, {progress.connected_count} of {progress.goal} connected")
    return first_links[0]


def _with_guess(board: Board, child: Progress, link: Link, *, connected: bool) -> Progress:
    assign(child, link, connected=connected)
    return complete(board, child)


def _guess(board: Board, progress: Progress, link: Link) -> Progress:
    for connected in (True, False):
        with suppress(ValueError):
            return _with_guess(board, progress.copied(), link, connected=connected)
    raise BrokenCircuitError(f"no circuit through {link}")


def complete(board: Board, progress: Progress) -> Progress:
    """Settle and guess until the circuit is closed; ValueError if there is none."""
    run(board, progress)
    if has_undecided(board, progress):
        return _guess(board, progress, undecided_link(board, progress))
    if progress.connected_count != progress.goal:
        raise BrokenCircuitError(f"circuit has {progress.connected_count} links, expected {progress.goal}")
    return progress


def circuit_shapes(board: Board) -> dict[Point, Shape]:
    """The shape of every trace once the circuit is complete."""
    return deduced_shapes(board, complete(board, starting_progress(board)).links)
