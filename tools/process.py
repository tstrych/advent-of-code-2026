"""The one home of `subprocess`: every external command runs here, in the project root.

Captured runs set NO_COLOR, so what they print is plain text. Check semantics are explicit in the name:
  run_in_root(command)                    -> Completed, whatever the exit status (the caller reads `status`)
  run_in_root_within(command, timeout_s)  -> Completed, or Expired when the hard time limit killed it
  Completed.checked()                     -> stdout, or CommandFailedError on a non-zero exit
  run_attached(command)                   -> exit status, output streamed to this process's terminal
  git(*arguments)                         -> Completed of `git ARGUMENTS` (settings().publishing.git)
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass

from config.settings import project_root, settings


class CommandFailedError(RuntimeError):
    """A command run through Completed.checked() exited non-zero; the message holds its error output."""


@dataclass(frozen=True)
class Completed:
    """A command that ran to its end: exit status and both output streams."""

    command: tuple[str, ...]
    status: int
    stdout: str
    stderr: str

    @property
    def succeeded(self) -> bool:
        """Exit status 0."""
        return self.status == 0

    @property
    def output(self) -> str:
        """Stdout followed by stderr."""
        return self.stdout + self.stderr

    def checked(self) -> str:
        """Stdout stripped; CommandFailedError (with stderr, else stdout) when the command failed."""
        if not self.succeeded:
            error_output = (self.stderr or self.stdout).strip()
            program = " ".join(self.command[:2])
            raise CommandFailedError(f"{program} exited {self.status}: {error_output}")
        return self.stdout.strip()


@dataclass(frozen=True)
class Expired:
    """A command killed at its time limit."""

    command: tuple[str, ...]
    timeout_s: float


def _uncoloured() -> dict[str, str]:
    return {**os.environ, "NO_COLOR": "1"}


def _completed(finished: subprocess.CompletedProcess[str]) -> Completed:
    command = tuple(str(part) for part in finished.args)
    return Completed(command, finished.returncode, finished.stdout, finished.stderr)


def run_in_root(command: Sequence[str]) -> Completed:
    """Run to completion in the project root, capturing output; a non-zero exit is not an error here."""
    finished = subprocess.run(
        list(command), cwd=project_root(), capture_output=True, text=True, check=False, env=_uncoloured()
    )
    return _completed(finished)


def run_in_root_within(command: Sequence[str], timeout_s: float) -> Completed | Expired:
    """Like run_in_root, but the process is killed after `timeout_s` seconds (Expired)."""
    try:
        finished = subprocess.run(
            list(command),
            cwd=project_root(),
            capture_output=True,
            text=True,
            check=False,
            env=_uncoloured(),
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return Expired(tuple(command), timeout_s)
    return _completed(finished)


def run_attached(command: Sequence[str]) -> int:
    """Run in the project root with output going straight to the terminal; the exit status."""
    return subprocess.run(list(command), cwd=project_root(), check=False).returncode


def git(*arguments: str) -> Completed:
    """Run git (settings().publishing.git) with these arguments in the project root, like run_in_root."""
    return run_in_root([settings().publishing.git, *arguments])
