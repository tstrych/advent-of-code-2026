"""Install or remove the daily launchd job that runs `aoc-auto` at 05:30 local time (CET).

usage: aoc-schedule install | uninstall | status

The plist is generated from this machine's paths at install time, so no personal paths live in the repo.
05:30 CET is 23:30 in AoC time (UTC-5): humans get 23.5 hours on each puzzle before the bot starts,
and aoc-auto picks the latest day whose head start is over, so a late wake never jumps onto a fresh
puzzle. launchd runs a missed
job when the Mac wakes; the Mac must be awake (on power, lid open or clamshell) and the user logged in.
"""

from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

from tools.common import ROOT

LABEL = "com.aoc.auto"
PLIST_PATH = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
RUN_HOUR = 5
RUN_MINUTE = 30
USAGE = "usage: aoc-schedule install | uninstall | status"


def _domain() -> str:
    return f"gui/{os.getuid()}"


def _launchctl(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["launchctl", *arguments], capture_output=True, text=True, check=False)


def job_definition() -> dict[str, object]:
    """The launchd job: `uv run aoc-auto` in the project, logging into logs/."""
    uv_binary = shutil.which("uv")
    if uv_binary is None:
        sys.exit("uv not found on PATH")
    search_path = os.pathsep.join([str(Path(uv_binary).parent), "/opt/homebrew/bin", "/usr/bin", "/bin"])
    logs = ROOT / "logs"
    return {
        "Label": LABEL,
        "ProgramArguments": [uv_binary, "run", "aoc-auto"],
        "WorkingDirectory": str(ROOT),
        "EnvironmentVariables": {"PATH": search_path},
        "StartCalendarInterval": {"Hour": RUN_HOUR, "Minute": RUN_MINUTE},
        "StandardOutPath": str(logs / "launchd.out"),
        "StandardErrorPath": str(logs / "launchd.err"),
    }


def install() -> None:
    """Write the plist and (re)load it."""
    (ROOT / "logs").mkdir(exist_ok=True)
    PLIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with PLIST_PATH.open("wb") as plist_file:
        plistlib.dump(job_definition(), plist_file)
    _launchctl("bootout", _domain(), str(PLIST_PATH))
    loaded = _launchctl("bootstrap", _domain(), str(PLIST_PATH))
    if loaded.returncode:
        sys.exit(f"launchctl bootstrap failed: {loaded.stderr.strip()}")
    print(f"installed {PLIST_PATH.name}: daily at {RUN_HOUR:02d}:{RUN_MINUTE:02d}")


def uninstall() -> None:
    """Unload and delete the plist."""
    _launchctl("bootout", _domain(), str(PLIST_PATH))
    PLIST_PATH.unlink(missing_ok=True)
    print(f"removed {PLIST_PATH.name}")


def status() -> None:
    """Whether the job is loaded."""
    listed = _launchctl("print", f"{_domain()}/{LABEL}")
    print("loaded" if listed.returncode == 0 else "not loaded")


def main() -> None:
    """CLI entry point."""
    actions = {"install": install, "uninstall": uninstall, "status": status}
    requested = sys.argv[1] if len(sys.argv) > 1 else ""
    action = actions.get(requested)
    if action is None:
        sys.exit(USAGE)
    action()


if __name__ == "__main__":
    main()
