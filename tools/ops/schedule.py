"""Install or remove the daily launchd job that runs `advent-of-code-nightly` at 05:30 local time (CET).

usage: advent-of-code-schedule install | uninstall | status

The plist is generated from this machine's paths at install time, so no personal paths live in the repo.
05:30 CET is 23:30 in Advent of Code time (UTC-5): humans get 23.5 hours on each puzzle before the bot starts,
and advent-of-code-nightly picks the latest day whose head start is over, so a late wake never jumps onto a fresh
puzzle. launchd runs a missed
job when the Mac wakes; the Mac must be awake (on power, lid open or clamshell) and the user logged in.
Label, time and the LaunchAgents folder come from `settings().schedule`.
"""

from __future__ import annotations

import argparse
import os
import plistlib
import shutil
from collections.abc import Callable
from pathlib import Path

from config.settings import project_root, settings
from tools.process import Completed, run_in_root
from tools.runtime import fail


def plist_path() -> Path:
    """Where the job's plist is installed."""
    schedule = settings().schedule
    return schedule.launch_agents.expanduser() / f"{schedule.label}.plist"


def _domain() -> str:
    return f"gui/{os.getuid()}"


def _launchctl(*arguments: str) -> Completed:
    return run_in_root(["launchctl", *arguments])


def _logs() -> Path:
    return project_root() / settings().paths.logs


def job_definition() -> dict[str, object]:
    """The launchd job: `uv run advent-of-code-nightly` in the project, logging into logs/."""
    uv_binary = shutil.which("uv")
    if uv_binary is None:
        fail("uv not found on PATH")
    schedule = settings().schedule
    search_path = os.pathsep.join([str(Path(uv_binary).parent), *schedule.extra_search_path])
    return {
        "Label": schedule.label,
        "ProgramArguments": [uv_binary, "run", "advent-of-code-nightly"],
        "WorkingDirectory": str(project_root()),
        "EnvironmentVariables": {"PATH": search_path},
        "StartCalendarInterval": {"Hour": schedule.hour, "Minute": schedule.minute},
        "StandardOutPath": str(_logs() / "launchd.out"),
        "StandardErrorPath": str(_logs() / "launchd.err"),
    }


def install() -> None:
    """Write the plist and (re)load it."""
    schedule = settings().schedule
    target = plist_path()
    _logs().mkdir(exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as plist_file:
        plistlib.dump(job_definition(), plist_file)
    _launchctl("bootout", _domain(), str(target))
    loaded = _launchctl("bootstrap", _domain(), str(target))
    if not loaded.succeeded:
        fail(f"launchctl bootstrap failed: {loaded.stderr.strip()}")
    print(f"installed {target.name}: daily at {schedule.hour:02d}:{schedule.minute:02d}")


def uninstall() -> None:
    """Delete the plist, then unload the job by its label.

    The plist goes first: when the nightly removes its own job, bootout ends the running process, and a plist left
    behind would load the job again at the next login.
    """
    target = plist_path()
    target.unlink(missing_ok=True)
    _launchctl("bootout", f"{_domain()}/{settings().schedule.label}")
    print(f"removed {target.name}")


def status() -> None:
    """Whether the job is loaded."""
    listed = _launchctl("print", f"{_domain()}/{settings().schedule.label}")
    print("loaded" if listed.succeeded else "not loaded")


def actions() -> dict[str, Callable[[], None]]:
    """The sub-commands by name."""
    return {"install": install, "uninstall": uninstall, "status": status}


def main() -> None:
    """CLI entry point: advent-of-code-schedule install | uninstall | status."""
    parser = argparse.ArgumentParser(description="Manage the daily launchd job that runs advent-of-code-nightly.")
    parser.add_argument("action", choices=tuple(actions()))
    args = parser.parse_args()
    actions()[args.action]()


if __name__ == "__main__":
    main()
