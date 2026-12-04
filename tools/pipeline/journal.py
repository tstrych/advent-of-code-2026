"""The unattended run's journal: timestamped lines on stdout and in logs/auto.log."""

from __future__ import annotations

from whenever import Instant

from config.settings import project_root, settings
from tools.clock import log_stamp


def log(message: str) -> None:
    """Print with a timestamp and append to logs/auto.log."""
    line = f"{log_stamp(Instant.now())} {message}"
    print(line, flush=True)
    log_dir = project_root() / settings().paths.logs
    log_dir.mkdir(exist_ok=True)
    with (log_dir / settings().paths.auto_log).open("a") as log_file:
        log_file.write(f"{line}\n")
