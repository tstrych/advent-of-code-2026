"""Other days' unpublished folders are stashed around a publish commit and applied back after it, with no real git."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from pydantic import ConfigDict, Field

from lib.records import MutableRecord
from tools.process import Completed
from tools.publishing import parking

pytestmark = pytest.mark.unit

DAY = 6
COMMITTED = "published: https://github.com/example/advent-of-code/pull/9"
STASH = "4b3a9210c0ffee"
OLDER_STASH = "1111111111"
UNTRACKED = (
    "days/day05/solution/solve.py\ndays/day06/solution/solve.py\ndays/conftest.py\ndays/day05/tests/test_unit.py\n"
)
MODIFIED = "days/day03/output/PLAN.md\n"
RESTORED = "parked days/day03, days/day05 during the commit, restored"


class ParkingGit(MutableRecord):
    """Stands in for parking.git: planned output per subcommand, `stash_tops` read in turn; records every call."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    untracked: str = UNTRACKED
    stash_tops: Iterator[str] = Field(default_factory=lambda: iter((OLDER_STASH, STASH)))
    stash_entries: str = f"{STASH}\n{OLDER_STASH}\n"
    apply_status: int = 0
    calls: list[tuple[str, ...]] = Field(default_factory=list)

    def __call__(self, *arguments: str) -> Completed:
        """The finished git call."""
        self.calls.append(arguments)
        key = arguments[1] if arguments[0] == "stash" else arguments[0]
        if key == "rev-parse":
            return Completed(
                command=("git", *arguments),
                status=0,
                stdout=next(self.stash_tops),
                stderr="",
            )
        planned = {"ls-files": self.untracked, "diff": MODIFIED, "list": self.stash_entries}
        status = self.apply_status if key == "apply" else 0
        error = "conflict" if status else ""
        printed = planned.get(key, "")
        return Completed(command=("git", *arguments), status=status, stdout=printed, stderr=error)

    def stash_steps(self) -> list[str]:
        """The stash subcommands called, in order."""
        return [arguments[1] for arguments in self.calls if arguments[0] == "stash"]


@pytest.fixture
def parking_git(monkeypatch: pytest.MonkeyPatch) -> ParkingGit:
    """parking.git replaced by a recorder holding days 3 and 5 unpublished."""
    recorder = ParkingGit()
    monkeypatch.setattr(parking, "git", recorder)
    return recorder


def committed() -> str:
    """A commit step that succeeds."""
    return COMMITTED


def test_unpublished_are_other_day_folders(parking_git: ParkingGit) -> None:
    """Untracked and modified files name their day folders once; the published day and loose files are left out."""
    assert parking.unpublished_days(DAY) == ("days/day03", "days/day05")
    assert parking_git.calls


def test_other_days_are_stashed_and_restored(parking_git: ParkingGit) -> None:
    """The other day folders are stashed with untracked files, applied back, and their stash entry dropped."""
    status = parking.with_others_parked(DAY, committed)
    assert status == f"{COMMITTED} · {RESTORED}"
    assert parking_git.stash_steps() == ["push", "apply", "list", "drop"]
    pushes = [arguments for arguments in parking_git.calls if arguments[:2] == ("stash", "push")]
    assert pushes[0][-3:] == ("--", "days/day03", "days/day05")
    assert ("stash", "drop", "-q", "stash@{0}") in parking_git.calls


def test_nothing_unpublished_stashes_nothing(parking_git: ParkingGit, monkeypatch: pytest.MonkeyPatch) -> None:
    """With only the published day changed, the step runs alone and the status is its own."""
    monkeypatch.setattr(parking_git, "untracked", "days/day06/solution/solve.py\n")
    monkeypatch.setattr(parking, "unpublished_days", lambda _day: ())
    assert parking.with_others_parked(DAY, committed) == COMMITTED
    assert not parking_git.stash_steps()


def test_empty_stash_is_not_applied(parking_git: ParkingGit) -> None:
    """When the stash top did not move, nothing was parked, so no older stash is applied."""
    parking_git.stash_tops = iter((OLDER_STASH, OLDER_STASH))
    assert parking.with_others_parked(DAY, committed) == COMMITTED
    assert parking_git.stash_steps() == ["push"]


def test_failed_restore_keeps_the_stash(parking_git: ParkingGit) -> None:
    """A stash that can't be applied back stays in the stash list and the status names it."""
    parking_git.apply_status = 1
    status = parking.with_others_parked(DAY, committed)
    assert status == f"{COMMITTED} · parked days/day03, days/day05 NOT restored, still in git stash {STASH}: conflict"
    assert parking_git.stash_steps() == ["push", "apply"]


def failing_commit() -> str:
    """A commit step that crashes."""
    raise RuntimeError("hook crashed")


def test_crashed_commit_still_restores(parking_git: ParkingGit) -> None:
    """The stash is applied back even when the commit step raises."""
    with pytest.raises(RuntimeError, match="hook crashed"):
        parking.with_others_parked(DAY, failing_commit)
    assert parking_git.stash_steps() == ["push", "apply", "list", "drop"]
