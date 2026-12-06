"""Every aoc-* command, given bad arguments, prints its usage and names the problem, and exits non-zero.

Each case is refused by argument parsing alone, so nothing is fetched, published, scheduled or sent.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.cli.test_scripts_smoke import console_scripts
from tools.process import Completed, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.functional

USAGE_TIMEOUT_S = 30
UNKNOWN_OPTION = "--no-such-option"
UNRECOGNIZED = f"unrecognized arguments: {UNKNOWN_OPTION}"
NOT_A_DAY = "invalid int value: 'one'"
REFUSED_OPTION = ((UNKNOWN_OPTION,), UNRECOGNIZED)
REFUSED_DAY = (("one",), NOT_A_DAY)


type Refused = tuple[tuple[str, ...], str]


def bad_arguments() -> dict[str, Refused]:
    """Script -> (arguments its parser refuses, the text of the error naming the problem)."""
    return {
        "aoc": (("fetch", "1"), "invalid choice: 'fetch'"),
        "aoc-new": REFUSED_DAY,
        "aoc-check": REFUSED_OPTION,
        "aoc-scale": (("1",), "required: part"),
        "aoc-peek": REFUSED_DAY,
        "aoc-explore": REFUSED_DAY,
        "aoc-schedule": (("restart",), "invalid choice: 'restart'"),
        "aoc-publish": REFUSED_DAY,
        "aoc-guard": REFUSED_OPTION,
        "aoc-lint": (("--max", "many"), "invalid int value: 'many'"),
        "aoc-auto": (("--no-submit", "--rerun"), "not allowed with argument --no-submit"),
        "aoc-notify": (("subject only",), "required: body"),
        "aoc-test": REFUSED_OPTION,
        "aoc-mutate": REFUSED_DAY,
        "aoc-diagram": REFUSED_OPTION,
        "aoc-remove": (("3",), "required: paths"),
    }


def run_script(script: str, arguments: tuple[str, ...]) -> Completed:
    """The console script from the project env, run to its end."""
    executable = Path(python_executable()).parent / script
    completed = run_in_root_within([str(executable), *arguments], USAGE_TIMEOUT_S)
    assert isinstance(completed, Completed), f"{script} still running after {USAGE_TIMEOUT_S}s"
    return completed


@pytest.mark.parametrize("script", sorted(bad_arguments()))
def test_bad_arguments_are_explained(script: str) -> None:
    """Non-zero exit, a usage line and the offending argument in the error output."""
    arguments, problem = bad_arguments()[script]
    completed = run_script(script, arguments)
    assert not completed.succeeded
    assert "usage:" in completed.stderr.lower(), completed.output
    assert problem in completed.stderr, completed.output


def test_every_script_is_covered() -> None:
    """A new console script needs a bad-arguments case here."""
    assert sorted(bad_arguments()) == console_scripts()
