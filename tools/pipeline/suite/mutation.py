"""Mutation testing of one day: how many deliberately broken versions of its solution its tests catch.

usage: advent-of-code-mutation-test DAY
  Copies the project's code, the test plugins and days/dayNN (inputs included, all git-ignored) into a scratch folder,
  points mutmut at that day's solution package with its own suite plus tests/test_days.py, and writes
  days/dayNN/output/mutation.json. Prints one line, e.g. `day02 mutation 53/54 caught (98%) | survived: colors...`,
  and exits non-zero below settings().testing.day_mutation_floor. Coverage says the code ran; this says the tests
  would notice it being wrong. The nightly test phase runs it once the suite is green.
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TypedDict

from pydantic import TypeAdapter

from config.settings import project_root, settings
from tools.day_files import day_dir, output_dir
from tools.process import Completed, run_in_folder_within
from tools.runtime import exit_with, python_executable


class MutmutStats(TypedDict):
    """The part of mutmut's export-cicd-stats file read here."""

    killed: int
    survived: int
    total: int


@dataclass(frozen=True)
class MutationReport:
    """Mutants made from a day's solution, how many its tests caught, and the names of those that survived."""

    caught: int
    total: int
    survivors: tuple[str, ...]

    @property
    def score(self) -> float:
        """Percent of mutants caught; a solution with nothing to mutate scores 100."""
        return 100 * self.caught / self.total if self.total else 100

    @property
    def strong(self) -> bool:
        """The score reaches settings().testing.day_mutation_floor."""
        return self.score >= settings().testing.day_mutation_floor

    @classmethod
    def none(cls) -> MutationReport:
        """No mutation run (the suite never went green, or the phase did not run): nothing made, nothing to judge."""
        return cls(caught=0, total=0, survivors=())

    @classmethod
    def failed(cls, reason: str) -> MutationReport:
        """A run that produced no stats counts as nothing caught: its single 'survivor' is why."""
        return cls(caught=0, total=1, survivors=(reason,))

    def text(self) -> str:
        """`mutation 53/54 caught (98%, floor 80%)`, or that it did not run."""
        if not self.total:
            return "mutation not run"
        floor = settings().testing.day_mutation_floor
        return f"mutation {self.caught}/{self.total} caught ({self.score:.0f}%, floor {floor:.0f}%)"

    def line(self, day: int) -> str:
        """`day02 mutation 53/54 caught (98%)`, plus the first survivors' names."""
        verdict = f"day{day:02d} mutation {self.caught}/{self.total} caught ({self.score:.0f}%)"
        shown = self.survivors[: settings().testing.mutation_survivors_shown]
        return f"{verdict} | survived: {', '.join(shown)}" if shown else verdict


def mutation_pytest_args() -> list[str]:
    """Pytest's arguments under mutmut: fixed order and a derandomised hypothesis profile.

    No option that only tests/conftest.py registers (such as --answers-day): mutmut runs just the tests covering a
    mutant, and when those all live under days/dayNN that conftest is never loaded, so pytest would refuse the
    option and every such mutant would count as not caught. The copy holds one day, so tests/test_days.py checks
    only that day anyway.
    """
    fixed = ["-p", "no:randomly", "-p", "no:cacheprovider", "--hypothesis-profile=mutation"]
    return [*fixed, "-o", "addopts=--strict-markers --benchmark-disable"]


def toml_array(key: str, strings: list[str]) -> str:
    """`key = ["a", "b"]`: JSON's string quoting is valid TOML for these plain paths and flags."""
    return f"{key} = {json.dumps(strings)}"


def mutmut_section(day: int) -> str:
    """The [tool.mutmut] table for one day: mutate its solution, run its suite and its examples and answers."""
    day_folder = day_dir(day).relative_to(project_root()).as_posix()
    testing = settings().testing
    lines = (
        toml_array("source_paths", [f"{day_folder}/{settings().paths.solution_folder}/"]),
        toml_array("also_copy", [*(f"{name}/" for name in testing.mutation_copied_folders), "days/", "tests/"]),
        toml_array("pytest_add_cli_args", mutation_pytest_args()),
        toml_array("pytest_add_cli_args_test_selection", [f"{day_folder}/", testing.answers_tests]),
        toml_array("do_not_mutate", [f"*/{testing.day_test_files}", f"*/{settings().paths.explore_file}"]),
    )
    return "\n".join(["[tool.mutmut]", *lines, 'process_isolation = "spawn"', ""])


def without_mutmut_table(pyproject: str) -> str:
    """pyproject.toml's text with the repository's own [tool.mutmut] table (for lib/) cut out."""
    head, header, tail = pyproject.partition("[tool.mutmut]")
    if not header:
        return pyproject
    _, next_table, rest = tail.partition("\n[")
    return f"{head}{'[' if next_table else ''}{rest}"


def copy_project(day: int, folder: Path) -> None:
    """The code, the test plugins and the day's folder into `folder`, with a pyproject.toml aimed at the day."""
    source = project_root()
    testing = settings().testing
    skipped = shutil.ignore_patterns(*settings().lint.skipped_dirs)
    for name in testing.mutation_copied_folders:
        shutil.copytree(source / name, folder / name, ignore=skipped)
    for name in testing.mutation_copied_files:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, folder / name)
    day_folder = day_dir(day).relative_to(source)
    shutil.copytree(day_dir(day), folder / day_folder, ignore=skipped)
    pyproject = folder / "pyproject.toml"
    pyproject.write_text(f"{without_mutmut_table(pyproject.read_text())}\n{mutmut_section(day)}")


def survivor_names(listing: Completed) -> tuple[str, ...]:
    """Every mutant `mutmut results` lists as not killed: a survivor by name, any other status named after it.

    A `suspicious` or `timeout` mutant is not caught either, and saying so shows a broken test run at once.
    """
    listed = (line.strip().rpartition(": ") for line in listing.stdout.splitlines())
    uncaught = ((name, status) for name, separator, status in listed if separator and status != "killed")
    return tuple(uncaught_label(name, status) for name, status in uncaught)


def uncaught_label(name: str, status: str) -> str:
    """A survivor by name; any other uncaught status (suspicious, timeout) named after it."""
    return name if status == "survived" else f"{name} ({status})"


def mutate_in(folder: Path) -> MutationReport:
    """Run mutmut inside the prepared copy and read its stats and survivors."""
    testing = settings().testing
    mutmut = [python_executable(), "-m", "mutmut"]
    run = run_in_folder_within([*mutmut, "run"], folder, testing.mutation_timeout_s)
    if not isinstance(run, Completed):
        return MutationReport.failed(f"mutmut ran past {testing.mutation_timeout_s:.0f}s")
    run_in_folder_within([*mutmut, "export-cicd-stats"], folder, testing.mutation_timeout_s)
    stats_file = folder / testing.mutants_folder / testing.mutation_stats_file
    if not stats_file.exists():
        return MutationReport.failed(
            f"mutmut produced no stats: {run.output.strip()[-settings().pipeline.excerpt_chars :]}"
        )
    stats = TypeAdapter(MutmutStats).validate_json(stats_file.read_bytes())
    listing = run_in_folder_within([*mutmut, "results"], folder, testing.mutation_timeout_s)
    survivors = survivor_names(listing) if isinstance(listing, Completed) else ()
    return MutationReport(caught=stats["killed"], total=stats["total"], survivors=survivors)


def mutate_day(day: int) -> MutationReport:
    """Mutation-test day `day` in a scratch copy (removed afterwards) and record it in output/mutation.json."""
    testing = settings().testing
    scratch_root = project_root() / testing.scratch_root
    scratch_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=testing.mutation_scratch, dir=scratch_root) as scratch:
        copy_project(day, Path(scratch))
        report = mutate_in(Path(scratch))
    record = output_dir(day) / testing.mutation_record_file
    record.write_text(f"{json.dumps(asdict(report), indent=2)}\n")
    return report


def main() -> None:
    """CLI entry point: mutation-test one day, print its line, exit 1 below the floor."""
    parser = argparse.ArgumentParser(prog="advent-of-code-mutation-test", description=__doc__, allow_abbrev=False)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("day", type=int)
    day = parser.parse_args().day
    report = mutate_day(day)
    print(report.line(day))
    exit_with(0 if report.strong else 1)


if __name__ == "__main__":
    main()
