"""The mutation report's score and lines, and the mutmut configuration written for one day."""

from __future__ import annotations

import tomllib

import pytest

from config.settings import settings
from tools.pipeline.suite.mutation import (
    MutationReport,
    mutation_pytest_args,
    mutmut_section,
    survivor_names,
    toml_array,
    without_mutmut_table,
)
from tools.process import Completed

pytestmark = pytest.mark.unit

DAY = 2
CAUGHT = 53
TOTAL = 54
SURVIVORS = ("solve.x_part1__mutmut_3", "grid.x_walk__mutmut_7")
PYPROJECT = '[project]\nname = "puzzles"\n\n[tool.mutmut]\nsource_paths = ["lib/"]\n\n[tool.ruff]\nline-length = 120\n'


def test_score_and_strength() -> None:
    """53 of 54 caught is about 98% and strong; half caught is below the floor."""
    report = MutationReport(caught=CAUGHT, total=TOTAL, survivors=SURVIVORS)
    assert report.score == pytest.approx(100 * CAUGHT / TOTAL)
    assert report.strong
    assert not MutationReport(caught=1, total=2, survivors=()).strong


def test_nothing_to_mutate_scores_full() -> None:
    """No mutants: 100% and strong, and the text says mutation did not run."""
    nothing = MutationReport.none()
    assert (nothing.score, nothing.strong, nothing.text()) == (100, True, "mutation not run")


def test_failed_run_is_weak_and_says_why() -> None:
    """A run without stats counts as one survived mutant named by the reason."""
    failed = MutationReport.failed("mutmut ran past 900s")
    assert (failed.caught, failed.total, failed.survivors) == (0, 1, ("mutmut ran past 900s",))
    assert not failed.strong


def test_text_names_the_floor() -> None:
    """The report heading shows caught/total, the score and the floor."""
    floor = settings().testing.day_mutation_floor
    assert (
        MutationReport(caught=CAUGHT, total=TOTAL, survivors=()).text()
        == f"mutation 53/54 caught (98%, floor {floor:.0f}%)"
    )


def test_line_lists_survivors() -> None:
    """The CLI line names the day, the count and the surviving mutants; none listed means no tail."""
    assert MutationReport(caught=CAUGHT, total=TOTAL, survivors=SURVIVORS).line(DAY) == (
        "day02 mutation 53/54 caught (98%) | survived: solve.x_part1__mutmut_3, grid.x_walk__mutmut_7"
    )
    assert MutationReport(caught=TOTAL, total=TOTAL, survivors=()).line(DAY) == "day02 mutation 54/54 caught (100%)"


def test_pytest_args_pin_order() -> None:
    """Mutants run in a fixed order with the derandomised profile."""
    arguments = mutation_pytest_args()
    assert arguments[:2] == ["-p", "no:randomly"]
    assert "--hypothesis-profile=mutation" in arguments


def test_pytest_args_need_no_repo_conftest() -> None:
    """--answers-day exists only with tests/conftest.py loaded; mutants covered by day tests alone crashed on it."""
    option = settings().testing.answers_day_option
    assert all(not argument.startswith(option) for argument in mutation_pytest_args())


def test_toml_array_is_valid_toml() -> None:
    """The array line parses back to the same strings."""
    line = toml_array("also_copy", ["days/", 'odd "quoted"/'])
    assert tomllib.loads(line) == {"also_copy": ["days/", 'odd "quoted"/']}


def test_mutmut_section_aims_at_the_day() -> None:
    """The table mutates the day's solution (not its tests, nor explore.py) and selects its tests and answers."""
    table = tomllib.loads(mutmut_section(DAY))["tool"]["mutmut"]
    assert table["source_paths"] == ["days/day02/solution/"]
    assert table["pytest_add_cli_args_test_selection"] == ["days/day02/", settings().testing.answers_tests]
    assert table["process_isolation"] == "spawn"
    assert table["do_not_mutate"] == ["*/explore.py"]


def test_repository_mutmut_table_is_cut_out() -> None:
    """Only [tool.mutmut] goes; the tables around it stay."""
    cut = tomllib.loads(without_mutmut_table(PYPROJECT))
    assert cut == {"project": {"name": "puzzles"}, "tool": {"ruff": {"line-length": 120}}}


def test_last_table_cut_and_missing_table_kept() -> None:
    """A [tool.mutmut] at the end is cut to the end; a file without one is unchanged."""
    trailing = '[project]\nname = "puzzles"\n\n[tool.mutmut]\nsource_paths = ["lib/"]\n'
    assert tomllib.loads(without_mutmut_table(trailing)) == {"project": {"name": "puzzles"}}
    assert without_mutmut_table('[project]\nname = "puzzles"\n') == '[project]\nname = "puzzles"\n'


def test_survivors_are_read_from_the_listing() -> None:
    """Killed mutants are left out; survivors are named, other uncaught ones with their status, in listing order."""
    lines = ["    solve.x_part1__mutmut_1: killed", f"    {SURVIVORS[0]}: survived", f"    {SURVIVORS[1]}: survived"]
    lines.append("    solve.x_parse__mutmut_3: suspicious")
    listing = "\n".join(lines)
    expected = (*SURVIVORS, "solve.x_parse__mutmut_3 (suspicious)")
    assert (
        survivor_names(
            Completed(
                command=("mutmut", "results"),
                status=0,
                stdout=listing,
                stderr="",
            )
        )
        == expected
    )
