"""Test kinds and the per-day test summary that `aoc-test N` writes and the pipeline reads.

Every test carries exactly one kind marker (`pytestmark = pytest.mark.unit`, or a decorator). The summary lives
in days/dayNN/output/tests.json: whether the run was green, outcome counts per kind, line coverage of the day's
solution package, and the failing test ids. Both JSON files are validated on reading (pydantic TypeAdapter).

Where the day's private puzzle files are absent (CI), the tests that need them skip: a required kind then also
counts when its tests were skipped. The coverage floor holds either way (the other kinds must reach it alone).
"""

from __future__ import annotations

import json
from enum import Enum, StrEnum
from pathlib import Path
from typing import TypedDict

from pydantic import TypeAdapter

from config.settings import settings
from tools.day_files import input_dir, output_files


class TestKind(StrEnum):
    """The kinds of test this repo writes; each one is a registered pytest marker of the same name."""

    __test__ = False

    UNIT = "unit"
    COMPONENT = "component"
    FUNCTIONAL = "functional"
    ACCEPTANCE = "acceptance"
    REGRESSION = "regression"
    SMOKE = "smoke"
    PROPERTY = "property"
    FUZZ = "fuzz"
    CONTRACT = "contract"
    PERFORMANCE = "performance"
    PENETRATION = "penetration"


class KindTally(TypedDict):
    """Outcome counts of one kind."""

    passed: int
    failed: int
    skipped: int


class KindRun(TypedDict):
    """What the kind plugin's `--kind-summary PATH` writes: outcome counts per kind and the failing node ids."""

    kinds: dict[str, KindTally]
    failures: list[str]


class SuiteSummary(TypedDict):
    """One `aoc-test N` run of a day's tests."""

    green: bool
    kinds: dict[str, KindTally]
    coverage: float
    failures: list[str]


class PuzzleFiles(Enum):
    """Whether the day's private input/ folder (puzzle, examples, input) is present: locally yes, on CI no."""

    PRESENT = "present"
    ABSENT = "absent"

    @classmethod
    def of(cls, day: int) -> PuzzleFiles:
        """PRESENT when days/dayNN/input/ holds files; a missing or empty folder (CI) is ABSENT."""
        folder = input_dir(day)
        has_files = folder.is_dir() and any(entry.is_file() for entry in folder.iterdir())
        return cls.PRESENT if has_files else cls.ABSENT


def missing_kinds(summary: SuiteSummary, puzzle_files: PuzzleFiles = PuzzleFiles.PRESENT) -> tuple[TestKind, ...]:
    """Kinds every day must have (settings().testing.required_day_kinds) that have no passing test.

    Without the puzzle files, a kind whose tests were all skipped (they need those files) is not missing.
    """
    absent = puzzle_files is PuzzleFiles.ABSENT
    passed = {kind for kind, tally in summary["kinds"].items() if tally["passed"]}
    skipped = {kind for kind, tally in summary["kinds"].items() if tally["skipped"]}
    present = passed | skipped if absent else passed
    required = (TestKind(kind) for kind in settings().testing.required_day_kinds)
    return tuple(kind for kind in required if kind not in present)


def red_reasons(summary: SuiteSummary, puzzle_files: PuzzleFiles = PuzzleFiles.PRESENT) -> list[str]:
    """Why a run is not green, apart from pytest itself: missing kinds, low coverage, failing tests."""
    reasons: list[str] = []
    missing = missing_kinds(summary, puzzle_files)
    if missing:
        reasons.append(f"missing {', '.join(missing)}")
    floor = settings().testing.day_coverage_floor
    coverage = summary["coverage"]
    if coverage < floor:
        reasons.append(f"coverage {coverage:.0f}% < {floor:g}%")
    failures = summary["failures"]
    limit = settings().testing.max_listed_failures
    listed = ", ".join(failures[:limit])
    hidden = len(failures) - limit
    if hidden > 0:
        listed = f"{listed} (+{hidden} more)"
    if failures:
        reasons.append(f"failing {listed}")
    return reasons


def kind_cell(kind: str, tally: KindTally) -> str:
    """`unit 4` when every test of the kind passed, else `unit 3/4` (passed / ran)."""
    passed = tally["passed"]
    ran = passed + tally["failed"] + tally["skipped"]
    shown = str(passed) if passed == ran else f"{passed}/{ran}"
    return f"{kind} {shown}"


def summary_line(day: int, summary: SuiteSummary, reasons: list[str]) -> str:
    """`day02 tests GREEN | unit 4 · smoke 1 | coverage 96%`, plus `| reason; reason` when red."""
    status = "GREEN" if summary["green"] else "RED"
    cells = [kind_cell(kind, tally) for kind, tally in summary["kinds"].items()]
    coverage = summary["coverage"]
    kinds_cell = " · ".join(cells) or "no tests"
    sections = [f"day{day:02d} tests {status}", kinds_cell, f"coverage {coverage:.0f}%"]
    return " | ".join([*sections, "; ".join(reasons)] if reasons else sections)


def save_summary(day: int, summary: SuiteSummary) -> None:
    """Write days/dayNN/output/tests.json."""
    target = output_files(day).tests_summary
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"{json.dumps(summary, indent=2)}\n")


def load_summary(day: int) -> SuiteSummary:
    """Read and validate days/dayNN/output/tests.json; FileNotFoundError when the day's tests never ran."""
    return TypeAdapter(SuiteSummary).validate_json(output_files(day).tests_summary.read_bytes())


def read_kind_run(path: Path) -> KindRun:
    """What the kind plugin wrote, validated (no kinds and no failures when the file is missing: nothing ran)."""
    if not path.exists():
        return KindRun(kinds={}, failures=[])
    return TypeAdapter(KindRun).validate_json(path.read_bytes())
