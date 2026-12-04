"""Test kinds and the per-day test summary that `aoc-test N` writes and the pipeline reads.

Every test carries exactly one kind marker (`pytestmark = pytest.mark.unit`, or a decorator). The summary lives
in days/dayNN/output/tests.json: whether the run was green, outcome counts per kind, line coverage of the day's
solution package, and the failing test ids.
"""

from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import TypedDict

from config.settings import settings
from tools.day_files import output_dir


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


def missing_kinds(summary: SuiteSummary) -> tuple[TestKind, ...]:
    """Kinds every day must have (settings().testing.required_day_kinds) that have no passing test."""
    passing = {kind for kind, tally in summary["kinds"].items() if tally["passed"]}
    required = (TestKind(kind) for kind in settings().testing.required_day_kinds)
    return tuple(kind for kind in required if kind not in passing)


def capped_ids(test_ids: list[str]) -> str:
    """The first settings().testing.max_listed_failures ids, then how many more there are."""
    limit = settings().testing.max_listed_failures
    more = f" (+{len(test_ids) - limit} more)" if len(test_ids) > limit else ""
    return f"{', '.join(test_ids[:limit])}{more}"


def red_reasons(summary: SuiteSummary) -> list[str]:
    """Why a run is not green, apart from pytest itself: missing kinds, low coverage, failing tests."""
    floor = settings().testing.day_coverage_floor
    missing = ", ".join(missing_kinds(summary))
    coverage = summary["coverage"]
    reasons = (
        f"missing {missing}" if missing else "",
        f"coverage {coverage:.0f}% < {floor:g}%" if coverage < floor else "",
        f"failing {capped_ids(summary['failures'])}" if summary["failures"] else "",
    )
    return [reason for reason in reasons if reason]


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
    target = output_dir(day) / settings().paths.tests_summary
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"{json.dumps(summary, indent=2)}\n")


def load_summary(day: int) -> SuiteSummary:
    """Read days/dayNN/output/tests.json; FileNotFoundError when the day's tests never ran."""
    raw: SuiteSummary = json.loads((output_dir(day) / settings().paths.tests_summary).read_text())
    return raw


def read_kind_run(path: Path) -> KindRun:
    """What the kind plugin wrote (no kinds and no failures when the file is missing: nothing ran)."""
    if not path.exists():
        return KindRun(kinds={}, failures=[])
    stored: KindRun = json.loads(path.read_text())
    return stored
