"""Per-module coverage floors: every module reaches its floor, and an exception is a ratchet, never a free pass."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from config.settings import settings
from tools.suite_reports import coverage_shortfalls, module_floor, total_coverage

FLOOR = 80
EXCEPTION_FLOOR = 50
MARGIN = 5
WELL_COVERED = "tools/well.py"
EXCEPTED = "tools/excepted.py"
UNMEASURED = "tools/gone.py"
TOTAL = 87.5


@pytest.fixture
def floors(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """A floor of 80%, a 5-point ratchet margin and one exception of 50% for tools/excepted.py."""
    monkeypatch.setenv("ADVENT_OF_CODE_TESTING__MODULE_COVERAGE_FLOOR", str(FLOOR))
    monkeypatch.setenv("ADVENT_OF_CODE_TESTING__COVERAGE_RATCHET_MARGIN", str(MARGIN))
    monkeypatch.setenv("ADVENT_OF_CODE_TESTING__MODULE_COVERAGE_EXCEPTIONS", json.dumps({EXCEPTED: EXCEPTION_FLOOR}))
    settings.cache_clear()
    yield
    settings.cache_clear()


def report(folder: Path, percents: dict[str, float]) -> Path:
    """A coverage.py JSON report in `folder` with these per-file percentages (and the fields it also carries)."""
    files = {
        name: {"summary": {"percent_covered": percent, "num_statements": 10}, "executed_lines": [1]}
        for name, percent in percents.items()
    }
    path = folder / "coverage.json"
    totals = {"percent_covered": TOTAL, "num_statements": 10 * len(files)}
    path.write_text(json.dumps({"meta": {"version": "7"}, "files": files, "totals": totals}))
    return path


@pytest.mark.unit
@pytest.mark.usefixtures("floors")
def test_floor_is_the_exception_or_the_common_one() -> None:
    """A module with an exception gets its own floor, every other module the common one."""
    assert module_floor(EXCEPTED) == EXCEPTION_FLOOR
    assert module_floor(WELL_COVERED) == FLOOR


@pytest.mark.component
@pytest.mark.usefixtures("floors")
def test_modules_at_their_floors_pass(project_scratch: Path) -> None:
    """At or above the floor, and an exception not yet outgrown, there is nothing to report."""
    path = report(project_scratch, {WELL_COVERED: FLOOR, EXCEPTED: EXCEPTION_FLOOR + MARGIN - 1})
    assert coverage_shortfalls(path) == []


@pytest.mark.component
@pytest.mark.usefixtures("floors")
def test_module_under_its_floor_is_named(project_scratch: Path) -> None:
    """Under the common floor or under its exception, the module is reported with both percentages."""
    path = report(project_scratch, {WELL_COVERED: 79.4, EXCEPTED: 40})
    assert coverage_shortfalls(path) == [
        f"{EXCEPTED} coverage 40% < {EXCEPTION_FLOOR}%",
        f"{WELL_COVERED} coverage 79% < {FLOOR}%",
    ]


@pytest.mark.component
@pytest.mark.usefixtures("floors")
def test_outgrown_exception_must_be_raised(project_scratch: Path) -> None:
    """Covered the ratchet margin past its exception, the module fails until the exception moves up."""
    path = report(project_scratch, {EXCEPTED: EXCEPTION_FLOOR + MARGIN})
    shortfalls = coverage_shortfalls(path)
    assert len(shortfalls) == 1
    assert shortfalls[0].startswith(f"{EXCEPTED} coverage 55% outgrew its exception {EXCEPTION_FLOOR}%: raise")


@pytest.mark.component
@pytest.mark.usefixtures("floors")
def test_exception_of_unmeasured_module_is_stale(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An exception naming a module the report does not measure must go."""
    monkeypatch.setenv("ADVENT_OF_CODE_TESTING__MODULE_COVERAGE_EXCEPTIONS", json.dumps({UNMEASURED: EXCEPTION_FLOOR}))
    settings.cache_clear()
    path = report(project_scratch, {WELL_COVERED: FLOOR})
    assert coverage_shortfalls(path) == [f"{UNMEASURED} has a coverage exception but is not measured: remove it"]


@pytest.mark.fuzz
def test_report_of_the_wrong_shape_is_refused(project_scratch: Path) -> None:
    """A report without per-file summaries fails validation instead of passing silently."""
    path = project_scratch / "coverage.json"
    path.write_text(json.dumps({"files": {WELL_COVERED: {"percent": FLOOR}}}))
    with pytest.raises(ValueError, match="summary"):
        coverage_shortfalls(path)


@pytest.mark.unit
def test_total_is_the_reports_total(project_scratch: Path) -> None:
    """The whole run's coverage is the report's totals, not an average of its files."""
    assert total_coverage(report(project_scratch, {WELL_COVERED: FLOOR})) == TOTAL


@pytest.mark.unit
def test_no_report_means_nothing_covered(project_scratch: Path) -> None:
    """Without a report (no test ran) the total is 0."""
    assert total_coverage(project_scratch / "coverage.json") == 0
