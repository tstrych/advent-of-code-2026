"""RET001: a retired abbreviation never comes back in a file git tracks or would track; the fix is named.

settings().lint.retired_names maps each retired word to its readable replacement. A word counts case-insensitively
when no letter or digit touches it, so a command prefix, an environment prefix and an identifier part all count,
while a longer word containing it does not. Files matching settings().lint.retired_names_exempt are history (agent
logs, archived e-mails, the prompt record) or the setting itself, and keep what they say.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from itertools import groupby
from pathlib import PurePosixPath

from config.settings import project_root, settings
from tools.lint.rules.scoped import Line
from tools.process import git

type Retired = Mapping[str, str]


def words_of(line: str) -> set[str]:
    """The line's runs of letters and digits, lower-cased: `ABC_time-2` gives abc, time and 2."""
    runs = groupby(line.lower(), key=str.isalnum)
    return {"".join(characters) for is_word, characters in runs if is_word}


def retired_word_lines(text: str, retired: Retired) -> list[tuple[Line, str]]:
    """(line, retired word) for every retired word that stands on its own in `text`."""
    known = set(retired)
    found_per_line = (sorted(words_of(line) & known) for line in text.splitlines())
    return [(number, word) for number, found in enumerate(found_per_line, start=1) for word in found]


def retired_name_issue(path: str, line: Line, word: str, retired: Retired) -> str:
    """The RET001 line for one retired word."""
    return f"{path}:{line} RET001 '{word}' is a retired abbreviation; write '{retired[word]}'"


def checked_paths(tracked: Iterable[str], exempt: Iterable[str]) -> list[str]:
    """The tracked paths that match none of the `exempt` glob patterns."""
    patterns = tuple(exempt)
    return [path for path in tracked if not _exempt(PurePosixPath(path), patterns)]


def _exempt(path: PurePosixPath, patterns: tuple[str, ...]) -> bool:
    return any(path.full_match(pattern) for pattern in patterns)


def tracked_files() -> list[str]:
    """Every file git tracks or would track (new files not ignored), repo-relative."""
    return git("ls-files", "--cached", "--others", "--exclude-standard").checked().splitlines()


def _file_issues(path: str, retired: Retired) -> list[str]:
    try:
        text = (project_root() / path).read_text()
    except UnicodeDecodeError, FileNotFoundError, IsADirectoryError:
        return []
    return [retired_name_issue(path, line, word, retired) for line, word in retired_word_lines(text, retired)]


def retired_in_tracked_files(retired: Retired, exempt: Iterable[str]) -> list[str]:
    """RET001 lines for every tracked text file outside `exempt`; binary, deleted and folder entries are skipped."""
    return [issue for path in checked_paths(tracked_files(), exempt) for issue in _file_issues(path, retired)]


def retired_name_issues() -> list[str]:
    """RET001 lines for the whole repository, from settings().lint."""
    lint = settings().lint
    return retired_in_tracked_files(lint.retired_names, lint.retired_names_exempt)
