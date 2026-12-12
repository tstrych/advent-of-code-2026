"""advent-of-code-mutation-test with a stand-in mutmut: timeouts, missing stats, survivors, scratch copy, record.

mutmut never runs: run_in_folder_within is replaced by FakeMutmut, which writes the stats file mutmut would.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import Field

from config.settings import project_root, settings
from lib.records import MutableRecord
from tools.day_files import day_dir, output_dir
from tools.pipeline.suite.mutation import MutationReport, mutate_day, mutate_in
from tools.process import Completed, Expired

pytestmark = pytest.mark.component

DAY = 4
RUNNER = "tools.pipeline.suite.mutation.run_in_folder_within"
SURVIVOR = "solve.x_part2__mutmut_5"
LISTING = f"    solve.x_part1__mutmut_1: killed\n    {SURVIVOR}: survived\n"
MUTMUT_OUTPUT = "mutmut: 0 mutants generated, solution folder empty"


class FakeMutmut(MutableRecord):
    """Plays `mutmut run | export-cicd-stats | results` in a folder; `stats` is what the export writes, if anything."""

    stats: dict[str, int] = Field(default_factory=dict)
    expiring: frozenset[str] = frozenset()
    commands: list[str] = Field(default_factory=list)
    pyprojects: list[str] = Field(default_factory=list)
    folders: list[Path] = Field(default_factory=list)
    copied: set[str] = Field(default_factory=set)

    def __call__(self, command: Sequence[str], folder: Path, timeout_s: float) -> Completed | Expired:
        """Answer one mutmut subcommand."""
        subcommand = command[-1]
        self.commands.append(subcommand)
        self.folders.append(folder)
        if subcommand == "run":
            self._record_copy(folder)
        if subcommand in self.expiring:
            return Expired(command=tuple(command), timeout_s=timeout_s)
        if subcommand == "export-cicd-stats" and self.stats:
            self._export(folder)
        listing = LISTING if subcommand == "results" else MUTMUT_OUTPUT
        return Completed(command=tuple(command), status=0, stdout=listing, stderr="")

    def _record_copy(self, folder: Path) -> None:
        pyproject = folder / "pyproject.toml"
        if pyproject.exists():
            self.pyprojects.append(pyproject.read_text())
        solutions = folder.rglob("solve.py")
        self.copied.update(path.relative_to(folder).as_posix() for path in solutions)

    def _export(self, folder: Path) -> None:
        testing = settings().testing
        stats_file = folder / testing.mutants_folder / testing.mutation_stats_file
        stats_file.parent.mkdir(parents=True, exist_ok=True)
        stats_file.write_text(json.dumps(self.stats))


def mutate_with(monkeypatch: pytest.MonkeyPatch, fake: FakeMutmut, folder: Path) -> MutationReport:
    """mutate_in `folder` with `fake` in place of mutmut."""
    monkeypatch.setattr(RUNNER, fake)
    return mutate_in(folder)


def test_stats_and_survivors_make_the_report(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """Killed and total come from the stats file, survivors from `mutmut results`."""
    fake = FakeMutmut(stats={"killed": 9, "survived": 1, "total": 10})
    report = mutate_with(monkeypatch, fake, project_scratch)
    assert report == MutationReport(caught=9, total=10, survivors=(SURVIVOR,))
    assert fake.commands == ["run", "export-cicd-stats", "results"]


def test_timed_out_run_fails(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """Mutmut past its limit is a failed report and nothing else is asked of it."""
    fake = FakeMutmut(expiring=frozenset(("run",)))
    report = mutate_with(monkeypatch, fake, project_scratch)
    timeout = settings().testing.mutation_timeout_s
    assert report == MutationReport.failed(f"mutmut ran past {timeout:.0f}s")
    assert fake.commands == ["run"]


def test_missing_stats_fail_with_the_output(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """No stats file: a failed report quoting what mutmut printed."""
    report = mutate_with(monkeypatch, FakeMutmut(), project_scratch)
    assert report == MutationReport.failed(f"mutmut produced no stats: {MUTMUT_OUTPUT}")
    assert not report.strong


def test_expired_listing_names_no_survivors(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """The counts still stand when `mutmut results` times out; only the names are missing."""
    stats = {"killed": 3, "survived": 1, "total": 4}
    fake = FakeMutmut(stats=stats, expiring=frozenset(("results",)))
    assert mutate_with(monkeypatch, fake, project_scratch) == MutationReport(caught=3, total=4, survivors=())


def plant_day() -> None:
    """A minimal day in the scratch days/: a solution module and an output folder."""
    solution = day_dir(DAY) / settings().paths.solution_folder
    solution.mkdir(parents=True)
    (solution / "solve.py").write_text("def part1() -> int:\n    return 1\n")
    output_dir(DAY).mkdir()


@pytest.mark.usefixtures("scratch_paths")
def test_mutate_day_copies_runs_and_records(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mutmut runs in a copy aimed at the day; the report lands in output/mutation.json and the copy is removed."""
    plant_day()
    fake = FakeMutmut(stats={"killed": 9, "survived": 1, "total": 10})
    monkeypatch.setattr(RUNNER, fake)
    report = mutate_day(DAY)
    record = output_dir(DAY) / settings().testing.mutation_record_file
    assert json.loads(record.read_text()) == {"caught": 9, "total": 10, "survivors": [SURVIVOR]}
    assert report.caught == 9
    copied_day = day_dir(DAY).relative_to(project_root()).as_posix()
    assert f"{copied_day}/solution/solve.py" in fake.copied
    assert fake.pyprojects[0].count("[tool.mutmut]") == 1
    assert not fake.folders[0].exists()
