"""Which Python files a lint stage checks: every .py under the given paths, minus environments, caches and homes."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from config.settings import project_root, settings


def _kept(candidate: Path) -> bool:
    skipped = settings().lint.skipped_dirs
    return set(skipped).isdisjoint(candidate.relative_to(project_root()).parts)


def python_files(paths: list[str]) -> list[Path]:
    """Every .py file under the given repo-relative paths, skipping environments and caches."""
    found: list[Path] = []
    for raw in paths:
        path = project_root() / raw
        if path.is_file() and path.suffix == ".py":
            found.append(path)
        elif path.is_dir():
            found.extend(candidate for candidate in sorted(path.rglob("*.py")) if _kept(candidate))
    return found


def relative(path: Path) -> str:
    """The file's path from the project root, with forward slashes."""
    return path.relative_to(project_root()).as_posix()


def _in_homes(relative_path: str, patterns: Iterable[str]) -> bool:
    return any(PurePosixPath(relative_path).full_match(pattern) for pattern in patterns)


def checked_files(paths: list[str], homes: Iterable[str]) -> list[Path]:
    """The Python files under `paths` that are not inside one of the `homes` glob patterns."""
    return [path for path in python_files(paths) if not _in_homes(relative(path), homes)]
