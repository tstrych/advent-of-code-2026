"""Every optional test kind is decided in PLAN.md's `## Test plan`: a test file, then a passing test, or why not."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from config.settings import settings
from tools.kinds import KindTally, SuiteSummary, kind_decisions, optional_kind_reasons

PLAN_WITH_EVERY_DECISION = """# Day 7
### component — notes above the test plan do not count
## Test plan
### smoke — `tests/test_smoke.py`
### component — not applicable: one module only, covered by functional tests
### regression — `tests/test_regression.py` (2 cases)
### performance — not applicable: both parts finish in milliseconds
### contract — `tests/test_contract.py`
"""


def tally_of(passed: int) -> KindTally:
    """A kind whose `passed` tests all passed."""
    return KindTally(passed=passed, failed=0, skipped=0)


def summary_with(**passed: int) -> SuiteSummary:
    """A green summary whose kinds passed the given number of tests."""
    kinds = {kind: tally_of(count) for kind, count in passed.items()}
    return SuiteSummary(green=True, kinds=kinds, coverage=100, failures=[])


@pytest.fixture
def plan_of_day(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Day 7's output/PLAN.md inside a scratch days folder."""
    monkeypatch.setenv("ADVENT_OF_CODE_PATHS__DAYS", str(project_scratch))
    settings.cache_clear()
    plan = project_scratch / "day07" / settings().paths.output_folder / settings().paths.plan_file
    plan.parent.mkdir(parents=True)
    yield plan
    settings.cache_clear()


@pytest.mark.unit
def test_only_headings_below_the_plan_decide() -> None:
    """A kind heading above `## Test plan` is not a decision; below it each heading maps kind to decision."""
    decisions = kind_decisions(PLAN_WITH_EVERY_DECISION)
    assert decisions["component"] == "not applicable: one module only, covered by functional tests"
    assert decisions["contract"] == "`tests/test_contract.py`"


@pytest.mark.functional
def test_a_plan_deciding_every_kind_is_accepted(plan_of_day: Path) -> None:
    """Planned kinds with passing tests and declined kinds with reasons give no red reason."""
    plan_of_day.write_text(PLAN_WITH_EVERY_DECISION)
    assert not optional_kind_reasons(7, summary_with(regression=2, contract=1))


@pytest.mark.functional
def test_planned_kind_without_a_test_is_red(plan_of_day: Path) -> None:
    """Planning contract tests and writing none is a red reason naming the kind."""
    plan_of_day.write_text(PLAN_WITH_EVERY_DECISION)
    assert optional_kind_reasons(7, summary_with(regression=2)) == [
        "test plan plans contract but no contract test passed"
    ]


@pytest.mark.functional
def test_an_undecided_or_unexplained_kind_is_red(plan_of_day: Path) -> None:
    """A missing heading, or a decline in fewer than the minimum words, is no decision."""
    plan_of_day.write_text("## Test plan\n### component — no\n### regression — `tests/test_regression.py`\n")
    reasons = optional_kind_reasons(7, summary_with(regression=1))
    assert [reason.split(" (")[0] for reason in reasons] == [
        "test plan: no decision for component",
        "test plan: no decision for performance",
        "test plan: no decision for contract",
    ]


@pytest.mark.fuzz
def test_a_day_without_a_plan_decides_nothing(plan_of_day: Path) -> None:
    """No PLAN.md at all: every optional kind is undecided, nothing crashes."""
    assert len(optional_kind_reasons(7, summary_with())) == len(settings().testing.optional_day_kinds)
    assert not plan_of_day.exists()
