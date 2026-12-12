"""The one home of `subprocess`: every external command runs here, in the project root.

Captured runs set NO_COLOR, so what they print is plain text. Check semantics are explicit in the name:
  run_in_root(command)                    -> Completed, whatever the exit status (the caller reads `status`)
  run_in_root_with(command, variables)    -> like run_in_root, with environment variables added
  run_in_root_within(command, timeout_s)  -> Completed, or Expired when the hard time limit killed it
  run_in_folder_within(command, folder, timeout_s) -> the same, run in another folder (a scratch project copy)
  Completed.checked()                     -> stdout, or CommandFailedError on a non-zero exit
  run_attached_with(command, variables)   -> exit status, output streamed to this process's terminal
  git(*arguments)                         -> Completed of `git ARGUMENTS` (settings().publishing.git)
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

from config.settings import project_root, settings
from lib.records import Record


class CommandFailedError(RuntimeError):
    """A command run through Completed.checked() exited non-zero; the message holds its error output."""


class Completed(Record):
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


class Expired(Record):
    """A command killed at its time limit."""

    command: tuple[str, ...]
    timeout_s: float


def _uncoloured(variables: Mapping[str, str]) -> dict[str, str]:
    return {**os.environ, "NO_COLOR": "1", **variables}


def _completed(finished: subprocess.CompletedProcess[str]) -> Completed:
    command = tuple(str(part) for part in finished.args)
    return Completed(command=command, status=finished.returncode, stdout=finished.stdout, stderr=finished.stderr)


def run_in_root(command: Sequence[str]) -> Completed:
    """Run to completion in the project root, capturing output; a non-zero exit is not an error here."""
    return run_in_root_with(command, {})


def run_in_root_with(command: Sequence[str], variables: Mapping[str, str]) -> Completed:
    """Like run_in_root, with `variables` added to (or overriding) the environment the command inherits."""
    finished = subprocess.run(
        list(command), cwd=project_root(), capture_output=True, text=True, check=False, env=_uncoloured(variables)
    )
    return _completed(finished)


def run_in_root_within(command: Sequence[str], timeout_s: float) -> Completed | Expired:
    """Like run_in_root, but the process is killed after `timeout_s` seconds (Expired)."""
    return run_in_folder_within(command, project_root(), timeout_s)


def run_in_folder_within(command: Sequence[str], folder: Path, timeout_s: float) -> Completed | Expired:
    """Like run_in_root_within, but in `folder` (a scratch copy of the project that a tool reads its config from)."""
    return run_in_folder_with(command, folder, timeout_s, {})


def run_in_folder_with(
    command: Sequence[str], folder: Path, timeout_s: float, variables: Mapping[str, str]
) -> Completed | Expired:
    """Like run_in_folder_within, with `variables` added to the environment."""
    try:
        finished = subprocess.run(
            list(command),
            cwd=folder,
            capture_output=True,
            text=True,
            check=False,
            env=_uncoloured(variables),
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return Expired(command=tuple(command), timeout_s=timeout_s)
    return _completed(finished)


def run_attached_with(command: Sequence[str], variables: Mapping[str, str]) -> int:
    """Run in the project root, output straight to the terminal, `variables` added to the environment; the status."""
    environment = {**os.environ, **variables}
    finished = subprocess.run(list(command), cwd=project_root(), check=False, env=environment)
    return finished.returncode


def git(*arguments: str) -> Completed:
    """Run git (settings().publishing.git) with these arguments in the project root, like run_in_root."""
    return run_in_root([settings().publishing.git, *arguments])
