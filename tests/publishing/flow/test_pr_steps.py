"""The git and gh steps of a publish: syncing the base branch, pushing a run's branch and opening its PR.

run_in_root is replaced by a recorder, so no real fetch, push or pull request ever happens.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import Field

from config.settings import settings
from lib.records import MutableRecord
from tools.process import Completed
from tools.publishing import pull_request

pytestmark = pytest.mark.unit

PR_URL = "https://github.com/example/advent-of-code/pull/7"
BRANCH = "day/05-20261205-053012"
TITLE = "day 05: solved"


class FakeRemote(MutableRecord):
    """Stands in for run_in_root: each command's second word in `failing` exits 1 with `error`; gh prints PR_URL."""

    failing: frozenset[str] = frozenset()
    error: str = "remote: permission denied"
    commands: list[tuple[str, ...]] = Field(default_factory=list)

    def __call__(self, command: Sequence[str]) -> Completed:
        """The finished git or gh call."""
        self.commands.append(tuple(command))
        if command[1] in self.failing:
            return Completed(command=tuple(command), status=1, stdout="", stderr=self.error)
        printed = f"{PR_URL}\n" if command[0] == settings().publishing.gh else ""
        return Completed(command=tuple(command), status=0, stdout=printed, stderr="")

    def steps(self) -> list[str]:
        """The second word of each command: fetch, merge, push, pr."""
        return [command[1] for command in self.commands]


def use_remote(monkeypatch: pytest.MonkeyPatch, remote: FakeRemote) -> FakeRemote:
    """Install the fake remote; returns it."""
    monkeypatch.setattr(pull_request, "run_in_root", remote)
    return remote


def test_sync_fast_forwards_from_the_remote(monkeypatch: pytest.MonkeyPatch) -> None:
    """The base branch is fetched from the remote, then fast-forwarded only."""
    remote = use_remote(monkeypatch, FakeRemote())
    publishing = settings().publishing
    assert pull_request.sync_base() == f"synced with {publishing.remote}/{publishing.base_branch}"
    assert remote.steps() == ["fetch", "merge"]
    assert "--ff-only" in remote.commands[1]


@pytest.mark.parametrize(("failing", "step"), [("fetch", "fetch failed"), ("merge", "fast-forward failed")])
def test_sync_failure_is_a_status_not_an_error(monkeypatch: pytest.MonkeyPatch, failing: str, step: str) -> None:
    """A failed fetch or a diverged base is reported in the status line with the step and git's error."""
    use_remote(monkeypatch, FakeRemote(failing=frozenset((failing,))))
    status = pull_request.sync_base()
    assert status.startswith("not synced with")
    assert step in status
    assert "permission denied" in status


def test_pull_request_pushes_head_then_opens(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """HEAD goes to the run's own branch; the PR targets the base branch with the given title and body file."""
    remote = use_remote(monkeypatch, FakeRemote())
    body_file = project_scratch / "body.md"
    assert pull_request.open_pull_request(BRANCH, TITLE, body_file) == PR_URL
    push, create = remote.commands
    assert push[-1] == f"HEAD:refs/heads/{BRANCH}"
    publishing = settings().publishing
    assert create[create.index("--base") + 1] == publishing.base_branch
    assert create[create.index("--head") + 1] == BRANCH
    assert create[create.index("--body-file") + 1] == str(body_file)


def test_failed_push_opens_no_pull_request(monkeypatch: pytest.MonkeyPatch, project_scratch: Path) -> None:
    """A rejected push raises PublishError naming the step, its error cut short, and gh is never called."""
    long_error = "x" * (settings().publishing.push_error_chars * 2)
    remote = use_remote(monkeypatch, FakeRemote(failing=frozenset(("push",)), error=long_error))
    with pytest.raises(pull_request.PublishError, match=r"^push failed") as raised:
        pull_request.open_pull_request(BRANCH, TITLE, project_scratch / "body.md")
    assert remote.steps() == ["push"]
    assert len(str(raised.value)) < len(long_error)


def test_red_day_opens_an_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    """A day kept local opens an issue whose body is the archived e-mail; the status names its URL."""
    remote = use_remote(monkeypatch, FakeRemote())
    body = Path(settings().testing.scratch_root) / "email.md"
    assert pull_request.open_issue(TITLE, body) == f"issue: {PR_URL}"
    assert remote.commands == [
        (settings().publishing.gh, "issue", "create", "--title", TITLE, "--body-file", str(body))
    ]


def test_failed_issue_is_a_status_not_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gh failing (offline, no auth) never stops the run: the status says why."""
    use_remote(monkeypatch, FakeRemote(failing=frozenset(("issue",))))
    status = pull_request.open_issue(TITLE, Path("email.md"))
    assert status.startswith("issue not opened: gh issue create failed")
