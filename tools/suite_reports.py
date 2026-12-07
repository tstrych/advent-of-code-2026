"""What a pytest run reports, read back: coverage.py's JSON report and the kind plugin's tallies.

Coverage gives the total (a day's advent-of-code-test N) and each module against its own floor (the whole
advent-of-code-test).

The whole advent-of-code-test reads coverage.py's JSON report. A module below settings().testing.module_coverage_floor
fails the run, unless settings().testing.module_coverage_exceptions names it with a lower floor; such an exception is a
ratchet: once its module is covered well past it, the run fails until the exception is raised or removed.
"""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from pydantic import TypeAdapter

from config.settings import settings
from tools.kinds import KindTally


class FileSummary(TypedDict):
    """The share of statements run, as coverage.py's JSON report gives it per file and in total."""

    percent_covered: float


class FileCoverage(TypedDict):
    """One file's entry in coverage.py's JSON report."""

    summary: FileSummary


class FilesReport(TypedDict):
    """coverage.py's JSON report (--cov-report=json), by repo-relative file path."""

    files: dict[str, FileCoverage]


def module_floor(module: str) -> float:
    """The floor `module` must reach: its exception when it has one, else the common module floor."""
    testing = settings().testing
    return testing.module_coverage_exceptions.get(module, testing.module_coverage_floor)


def measured_modules(report_path: Path) -> dict[str, float]:
    """Percent covered per repo-relative module path, from coverage.py's JSON report."""
    report = TypeAdapter(FilesReport).validate_json(report_path.read_bytes())
    return {name: entry["summary"]["percent_covered"] for name, entry in report["files"].items()}


def below_floor(measured: dict[str, float]) -> list[str]:
    """One line per module under its floor."""
    return [
        f"{name} coverage {percent:.0f}% < {module_floor(name):.0f}%"
        for name, percent in sorted(measured.items())
        if percent < module_floor(name)
    ]


def outgrown_exceptions(measured: dict[str, float]) -> list[str]:
    """One line per exception whose module is covered past it by the ratchet margin, or is no longer measured."""
    testing = settings().testing
    lines: list[str] = []
    for name, floor in sorted(testing.module_coverage_exceptions.items()):
        if name not in measured:
            lines.append(f"{name} has a coverage exception but is not measured: remove it")
        elif measured[name] >= floor + testing.coverage_ratchet_margin:
            lines.append(f"{name} coverage {measured[name]:.0f}% outgrew its exception {floor:.0f}%: raise it")
    return lines


def coverage_shortfalls(report_path: Path) -> list[str]:
    """Every module under its floor, then every exception the ratchet says to raise or remove."""
    measured = measured_modules(report_path)
    return [*below_floor(measured), *outgrown_exceptions(measured)]


class CoverageReport(TypedDict):
    """coverage.py's JSON report (--cov-report=json); explore.py and test modules are omitted by [tool.coverage.run]."""

    totals: FileSummary


def total_coverage(report_path: Path) -> float:
    """Percent of all measured statements run (0 without a report)."""
    if not report_path.exists():
        return 0
    report = TypeAdapter(CoverageReport).validate_json(report_path.read_bytes())
    return report["totals"]["percent_covered"]


class KindRun(TypedDict):
    """What the kind plugin's `--kind-summary PATH` writes: outcome counts per kind and the failing node ids."""

    kinds: dict[str, KindTally]
    failures: list[str]


def read_kind_run(path: Path) -> KindRun:
    """What the kind plugin wrote, validated (no kinds and no failures when the file is missing: nothing ran)."""
    if not path.exists():
        return KindRun(kinds={}, failures=[])
    return TypeAdapter(KindRun).validate_json(path.read_bytes())
