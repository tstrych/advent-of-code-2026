"""What the fixer changed: text snapshots of the day folder before and after a fix, and their unified diff.

From round 2 the reviewer checks only this diff against the previous findings, so the review converges instead of
re-reading the whole day and finding new nits every round.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping
from pathlib import Path

from config.settings import settings
from tools.day_files import day_dir

type Snapshot = Mapping[str, str]


def snapshot_of(folder: Path) -> dict[str, str]:
    """The text of every reviewed file under `folder`, keyed by its path inside it; inputs, caches, e-mails skipped."""
    pipeline = settings().pipeline
    texts = {}
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        skipped = set(relative.parts) & set(pipeline.review_snapshot_skipped)
        if path.is_file() and path.suffix in pipeline.review_snapshot_suffixes and not skipped:
            texts[relative.as_posix()] = path.read_text()
    return texts


def day_snapshot(day: int) -> dict[str, str]:
    """The day folder's reviewed texts now."""
    return snapshot_of(day_dir(day))


def fix_diff(before: Snapshot, after: Snapshot) -> str:
    """Unified diff of every file the fix changed, added or deleted; a fixed sentence when nothing changed."""
    hunks: list[str] = []
    for path in sorted(before.keys() | after.keys()):
        old = before.get(path, "").splitlines(keepends=True)
        new = after.get(path, "").splitlines(keepends=True)
        old_name = path if path in before else "/dev/null"
        new_name = path if path in after else "/dev/null"
        hunks.extend(difflib.unified_diff(old, new, fromfile=old_name, tofile=new_name))
    return "".join(hunks).strip() or settings().pipeline.review_unchanged
