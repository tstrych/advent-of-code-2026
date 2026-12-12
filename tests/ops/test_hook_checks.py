"""The checks the Claude Code hook (.claude/hooks/quality_hooks.py) runs: only failures are reported, a hang is one.

The hook imports these functions; here they run in-process with the command runner replaced, so nothing is spawned.
"""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from pydantic import Field

from lib.records import MutableRecord
from tools.ops import hook_checks
from tools.process import Completed, Expired

type Call = tuple[tuple[str, ...], float]
Check = hook_checks.Check

TIMEOUT_S = 5.0
PASSING = Check(["uv", "run", "advent-of-code-check", "1"], TIMEOUT_S, "fix the examples")
FAILING = Check(["uv", "run", "advent-of-code-lint", "days"], TIMEOUT_S, "make the gate clean")
HANGING = Check(["uv", "run", "advent-of-code-test", "2"], TIMEOUT_S, "the suite is too slow")
LONG_REPORT = "head of a long report\nthe middle of the report\nquality: 3 issues\n"
TAIL_CHARS = 18


class FakeRunner(MutableRecord):
    """Stands in for run_in_root_within: PASSING exits 0, FAILING exits 1 with LONG_REPORT, HANGING expires."""

    calls: list[Call] = Field(default_factory=list)

    def __call__(self, command: Sequence[str], timeout_s: float) -> Completed | Expired:
        """Record the command and its limit; answer as the check it belongs to."""
        self.calls.append((tuple(command), timeout_s))
        if list(command) == HANGING.command:
            return Expired(command=tuple(command), timeout_s=timeout_s)
        status = 0 if list(command) == PASSING.command else 1
        return Completed(command=tuple(command), status=status, stdout=LONG_REPORT if status else "ok\n", stderr="")


@pytest.fixture
def runner(monkeypatch: pytest.MonkeyPatch) -> FakeRunner:
    """The fake runner installed in hook_checks."""
    fake = FakeRunner()
    monkeypatch.setattr(hook_checks, "run_in_root_within", fake)
    return fake


@pytest.mark.unit
def test_run_check_passes_status_and_output(runner: FakeRunner) -> None:
    """A finished command gives its exit status and stripped output, run with the check's own time limit."""
    assert hook_checks.run_check(PASSING.command, TIMEOUT_S) == (0, "ok")
    assert hook_checks.run_check(FAILING.command, TIMEOUT_S) == (1, LONG_REPORT.strip())
    assert runner.calls[0] == (tuple(PASSING.command), TIMEOUT_S)


@pytest.mark.unit
def test_timeout_counts_as_a_failure(runner: FakeRunner) -> None:
    """A killed command fails with the tool and its first argument named, plus "hook timeout"."""
    assert hook_checks.run_check(HANGING.command, TIMEOUT_S) == (1, "run advent-of-code-test hook timeout")
    assert runner.calls == [(tuple(HANGING.command), TIMEOUT_S)]


@pytest.mark.unit
@pytest.mark.usefixtures("runner")
def test_only_failed_checks_are_reported() -> None:
    """Passing checks vanish; each failure gives its whole output followed by its hint, in check order."""
    reported = hook_checks.failures((PASSING, FAILING, HANGING))
    assert reported == [LONG_REPORT.strip(), FAILING.hint, "run advent-of-code-test hook timeout", HANGING.hint]


@pytest.mark.unit
@pytest.mark.usefixtures("runner")
def test_tails_keep_the_end_of_each_output() -> None:
    """failure_tails keeps only the last characters of each failed output, where the summary line is."""
    tails = hook_checks.failure_tails((FAILING, PASSING), TAIL_CHARS)
    assert tails == [LONG_REPORT.strip()[-TAIL_CHARS:], FAILING.hint]
    assert tails[0].endswith("quality: 3 issues")


@pytest.mark.unit
@pytest.mark.usefixtures("runner")
def test_all_green_reports_nothing() -> None:
    """When every check passes, the hook has nothing to say."""
    assert not hook_checks.failures((PASSING,))
    assert not hook_checks.failure_tails((PASSING,), TAIL_CHARS)
