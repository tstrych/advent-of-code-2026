"""Publishing a day: the archived e-mail, what gets staged, and every way a publish stops short of a PR.

git, the guard, the verification commands and the PR step are replaced by recorders, and the day lives in a
scratch days folder, so the real repository is never staged, committed or pushed.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import Field

from config.settings import repo_relative, settings
from lib.records import MutableRecord, Record
from tools.day_files import day_dir, output_files
from tools.process import Completed
from tools.publishing import github, guard, parking
from tools.publishing.pull_request import PublishError

DAY = 5
SUBJECT = "solved"
BODY = "both parts right"
PR_URL = "https://github.com/example/advent-of-code/pull/9"
CHECK_LINE = "day05 p1=1 p2=2 ok"
DAY_NUMBER = "05"
PARKING_READS = ("ls-files", "diff")
BLOCKED = guard.LineFinding(path="days/day05/solution/solve.py", line=3, rule="session cookie")

pytestmark = pytest.mark.usefixtures("scratch_days")


class PublishGit(MutableRecord):
    """Stands in for github.git: records each call; `commit` exits with `commit_status`."""

    commit_status: int = 0
    calls: list[tuple[str, ...]] = Field(default_factory=list)

    def __call__(self, *arguments: str) -> Completed:
        """The finished git call."""
        self.calls.append(arguments)
        status = self.commit_status if arguments[0] == "commit" else 0
        return Completed(
            command=("git", *arguments), status=status, stdout="", stderr="nothing to commit" if status else ""
        )

    def subcommands(self) -> list[str]:
        """The git subcommands called, in order."""
        return [arguments[0] for arguments in self.calls]


def verification_run(command: Sequence[str]) -> Completed:
    """Stands in for run_in_root: advent-of-code-check prints CHECK_LINE first, advent-of-code-lint prints nothing."""
    printed = f"{CHECK_LINE}\ndetails\n" if "tools.verify.check" in command else ""
    return Completed(command=tuple(command), status=0, stdout=printed, stderr="")


class FakeGuard(Record):
    """Stands in for guard.scan: reports `findings` among one checked file."""

    findings: tuple[guard.LineFinding, ...] = ()

    def __call__(self) -> tuple[list[guard.LineFinding], int]:
        """The findings and the number of files checked."""
        return list(self.findings), 1


def opened(branch: str, _title: str, _body: Path) -> str:
    """Stands in for open_pull_request: the PR URL, after checking the branch is the day's."""
    prefix = settings().publishing.branch_prefix
    assert branch.startswith(f"{prefix}{DAY_NUMBER}-")
    return PR_URL


def push_refused(_branch: str, _title: str, _body: Path) -> str:
    """Stands in for open_pull_request when the push is refused."""
    raise PublishError("push failed: denied")


@pytest.fixture
def fake_git(monkeypatch: pytest.MonkeyPatch) -> PublishGit:
    """git, the guard, verification and the PR step all replaced; the guard passes and the PR opens."""
    recorder = PublishGit()
    monkeypatch.setattr(github, "git", recorder)
    monkeypatch.setattr(parking, "git", recorder)
    monkeypatch.setattr(github, "run_in_root", verification_run)
    monkeypatch.setattr(guard, "scan", FakeGuard())
    monkeypatch.setattr(github, "open_pull_request", opened)
    return recorder


@pytest.mark.functional
def test_publish_commits_and_opens_a_pr(fake_git: PublishGit) -> None:
    """A clean publish stages, commits with the trailer, and reports the PR URL."""
    status = github.commit_and_open_pull_request(DAY, ["days/day05"], "day 05: solved", Path("body.md"))
    assert status == f"published: {PR_URL}"
    assert fake_git.subcommands() == [*PARKING_READS, "add", "commit"]
    assert settings().publishing.trailer in fake_git.calls[-1]


@pytest.mark.functional
def test_guard_findings_unstage_and_stop(fake_git: PublishGit, monkeypatch: pytest.MonkeyPatch) -> None:
    """A guard finding unstages the paths, commits nothing and names the finding."""
    monkeypatch.setattr(guard, "scan", FakeGuard(findings=(BLOCKED,)))
    status = github.commit_and_open_pull_request(DAY, ["days/day05"], "msg", Path("body.md"))
    assert status == f"NOT published, advent-of-code-secret-guard blocked 1 finding(s): {BLOCKED}"
    assert fake_git.subcommands() == [*PARKING_READS, "add", "reset"]


@pytest.mark.functional
def test_failed_commit_is_reported(fake_git: PublishGit) -> None:
    """When git refuses the commit, the status carries git's message and no PR is attempted."""
    fake_git.commit_status = 1
    status = github.commit_and_open_pull_request(DAY, ["days/day05"], "msg", Path("body.md"))
    assert status == "NOT published, git commit failed: nothing to commit"


@pytest.mark.functional
@pytest.mark.usefixtures("fake_git")
def test_refused_push_keeps_the_local_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed push or PR leaves the commit local and says why."""
    monkeypatch.setattr(github, "open_pull_request", push_refused)
    status = github.commit_and_open_pull_request(DAY, ["days/day05"], "msg", Path("body.md"))
    assert status == "committed locally, pull request not opened: push failed: denied"


@pytest.mark.functional
@pytest.mark.usefixtures("fake_git")
def test_published_email_has_fresh_verification() -> None:
    """The archived e-mail starts with the subject and ends with fresh check and lint lines."""
    assert github.publish_day(DAY, SUBJECT, BODY, []) == f"published: {PR_URL}"
    text = next(output_files(DAY).emails.glob("*.md")).read_text()
    assert text.startswith(f"# {SUBJECT}\n")
    assert f"advent-of-code-check: {CHECK_LINE}\n" in text
    assert "advent-of-code-lint: (no output)" in text


@pytest.mark.functional
def test_solved_run_publishes_the_whole_day(fake_git: PublishGit) -> None:
    """A solved day also writes AGENT_LOG.md and stages the whole day folder; its archived e-mail is found later."""
    assert not github.has_archived_email(DAY)
    github.publish_day(DAY, SUBJECT, BODY, [])
    assert output_files(DAY).agent_log.read_text().startswith(f"# Day {DAY} agent log")
    assert ("add", "--", repo_relative(day_dir(DAY))) in fake_git.calls
    assert github.has_archived_email(DAY)
