"""Other days' unpublished work is stashed while a day is committed, so the commit hooks judge only what is published.

A day that ended red stays in the working tree (untracked or modified) for the user to read. The commit hooks run
the whole-repo gate on the working tree, so that day would fail every later day's commit. `with_others_parked`
stashes the other day folders, untracked files included, for the commit and applies the stash back after it. A stash
that can't be applied back stays in `git stash list` under settings().publishing.park_message, and the status says so.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from config.settings import repo_relative, settings
from tools.day_files import day_dir
from tools.process import git


@dataclass(frozen=True)
class NothingParked:
    """No other day had unpublished work."""


@dataclass(frozen=True)
class Parked:
    """The `folders` stashed as commit `stash`."""

    folders: tuple[str, ...]
    stash: str


def _day_folder(path: str) -> str:
    return "/".join(Path(path).parts[:2])


def _inside_a_folder(path: str) -> bool:
    return len(Path(path).parts) > 2


def unpublished_days(day: int) -> tuple[str, ...]:
    """The other day folders holding untracked or modified files, in order."""
    days_folder = f"{settings().paths.days}/"
    untracked = git("ls-files", "--others", "--exclude-standard", "--", days_folder).stdout.splitlines()
    modified = git("diff", "--name-only", "HEAD", "--", days_folder).stdout.splitlines()
    folders = {_day_folder(path) for path in (*untracked, *modified) if _inside_a_folder(path)}
    return tuple(sorted(folders - {repo_relative(day_dir(day))}))


def _stash_top() -> str:
    return git("rev-parse", "-q", "--verify", "refs/stash").stdout.strip()


def park(day: int) -> NothingParked | Parked:
    """Stash every other day's unpublished folder; nothing is parked when there is none or git stashed nothing."""
    folders = unpublished_days(day)
    if not folders:
        return NothingParked()
    before = _stash_top()
    git("stash", "push", "--include-untracked", "-q", "-m", settings().publishing.park_message, "--", *folders)
    after = _stash_top()
    if after == before:
        return NothingParked()
    return Parked(folders, after)


def unpark(held: NothingParked | Parked) -> tuple[str, ...]:
    """Apply the parked stash back and drop it; the notes for the status line (none when nothing was parked)."""
    match held:
        case NothingParked():
            return ()
        case Parked(folders=folders, stash=stash):
            named = ", ".join(folders)
            applied = git("stash", "apply", "-q", stash)
            if not applied.succeeded:
                reason = applied.stderr.strip() or applied.stdout.strip()
                return (f"parked {named} NOT restored, still in git stash {stash}: {reason}",)
            entries = git("stash", "list", "--format=%H").stdout.splitlines()
            if stash in entries:
                git("stash", "drop", "-q", f"stash@{{{entries.index(stash)}}}")
            return (f"parked {named} during the commit, restored",)


def with_others_parked(day: int, step: Callable[[], str]) -> str:
    """Run `step` (a commit) with the other days parked; its status, plus a note when anything was parked."""
    held = park(day)
    try:
        status = step()
    except Exception:
        unpark(held)
        raise
    return " · ".join((status, *unpark(held)))
