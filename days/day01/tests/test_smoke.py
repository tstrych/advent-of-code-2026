"""Smoke test for day 01: every example runs end to end, parse then each answered part, in under a second."""

import pytest

from days.conftest import DayFiles
from days.day01.solution import solve

pytestmark = pytest.mark.smoke

SMOKE_BUDGET_S = 1.0


def test_examples_run_end_to_end(day_files: DayFiles) -> None:
    """Each example with an expected answer goes through parse and its parts quickly; acceptance checks values."""
    seconds = day_files.example_seconds(solve.parse, {"p1": solve.part1, "p2": solve.part2})
    assert seconds, "no example with an expected answer in output/answers.json"
    slow = {name: elapsed for name, elapsed in seconds.items() if elapsed >= SMOKE_BUDGET_S}
    assert not slow, f"examples over {SMOKE_BUDGET_S}s: {slow}"
