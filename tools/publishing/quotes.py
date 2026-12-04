"""Verbatim puzzle text in a day's committed files (AoC asks that puzzle text is not redistributed).

Texts are compared with whitespace collapsed to single spaces, so re-wrapping a paragraph does not hide it. A run
of settings().guard.quote_chars characters that the day's private input/puzzle.md also contains is a quote. Only
files matching settings().guard.quote_checked_paths are compared, and only while the day's puzzle.md is present
(it is git-ignored, so absent on CI).
"""

from __future__ import annotations

import fnmatch
from pathlib import Path, PurePosixPath

from config.settings import settings
from tools.day_files import input_files

type Offset = int


def collapsed(text: str) -> str:
    """The text with every run of whitespace turned into one space."""
    return " ".join(text.split())


def _windows(text: str, length: int) -> list[str]:
    """Every run of `length` characters, by start offset."""
    starts = range(len(text) - length + 1)
    return [text[start : start + length] for start in starts]


def _quoted_offsets(document: str, puzzle: str, length: int) -> list[Offset]:
    puzzle_windows = set(_windows(puzzle, length))
    windows = enumerate(_windows(document, length))
    return [start for start, window in windows if window in puzzle_windows]


def _merged_spans(offsets: list[Offset], length: int) -> list[tuple[Offset, Offset]]:
    spans: list[tuple[Offset, Offset]] = []
    for start in offsets:
        if spans and start <= spans[-1][1]:
            spans[-1] = (spans[-1][0], start + length)
        else:
            spans.append((start, start + length))
    return spans


def quoted_passages(document: str, puzzle: str) -> list[str]:
    """Each passage of `document` (whitespace collapsed) copying `puzzle` verbatim.

    A passage is at least settings().guard.quote_chars long; overlapping and adjacent runs are merged.
    """
    length = settings().guard.quote_chars
    flat_document = collapsed(document)
    offsets = _quoted_offsets(flat_document, collapsed(puzzle), length)
    return [flat_document[start:end] for start, end in _merged_spans(offsets, length)]


def is_checked(path: str) -> bool:
    """A repo-relative path that may not quote its day's puzzle (plans, logs, e-mails, tests, solutions)."""
    return any(fnmatch.fnmatch(path, pattern) for pattern in settings().guard.quote_checked_paths)


def puzzle_of(path: str) -> Path:
    """days/dayNN/input/puzzle.md for a repo-relative path inside days/dayNN/."""
    day_folder = PurePosixPath(path).parts[1]
    return input_files(int(day_folder.removeprefix("day"))).puzzle


def copies_puzzle(path: str, text: str) -> bool:
    """The day file's text quotes its day's puzzle.md (False while that private file is absent)."""
    puzzle = puzzle_of(path)
    return puzzle.is_file() and bool(quoted_passages(text, puzzle.read_text()))
