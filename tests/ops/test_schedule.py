"""The daily launchd job: its plist, and what install / uninstall / status ask launchctl.

LaunchAgents and logs live in a scratch folder and launchctl is replaced by a recorder, so neither ~/Library nor
the real launchd is ever touched.
"""

from __future__ import annotations

import os
import plistlib
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from pydantic import Field

from config.settings import project_root, settings
from lib.records import MutableRecord
from tools.ops import schedule
from tools.process import Completed

LABEL = "com.example.advent-of-code-test"
HOUR = 6
MINUTE = 5
FAKE_UV = "/fake/tools/uv"
NOTHING_FAILS: frozenset[str] = frozenset()
PRINT_FAILS = frozenset(("print",))
STATUS_CASES = ((NOTHING_FAILS, "loaded"), (PRINT_FAILS, "not loaded"))


class ScheduleStoppedError(Exception):
    """Raised by the stand-in for tools.runtime.fail."""


def stop_schedule(message: str) -> None:
    """Stands in for fail(message) without ending the test process."""
    raise ScheduleStoppedError(message)


class FakeLaunchctl(MutableRecord):
    """Stands in for run_in_root: records each command and whether the plist existed; `failing` subcommands exit 1."""

    failing: frozenset[str] = frozenset()
    commands: list[tuple[str, ...]] = Field(default_factory=list)
    plist_seen: list[bool] = Field(default_factory=list)

    def __call__(self, command: Sequence[str]) -> Completed:
        """The finished launchctl call."""
        self.commands.append(tuple(command))
        self.plist_seen.append(schedule.plist_path().exists())
        status = 1 if command[1] in self.failing else 0
        return Completed(
            command=tuple(command), status=status, stdout="", stderr="launchctl said no\n" if status else ""
        )

    def subcommands(self) -> list[str]:
        """The launchctl subcommands called, in order."""
        return [command[1] for command in self.commands]


@pytest.fixture
def agents(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """LaunchAgents, logs, label and time redirected for one test, fail() stubbed; returns the LaunchAgents folder."""
    launch_agents = project_scratch / "LaunchAgents"
    overrides = {
        "ADVENT_OF_CODE_SCHEDULE__LAUNCH_AGENTS": str(launch_agents),
        "ADVENT_OF_CODE_SCHEDULE__LABEL": LABEL,
        "ADVENT_OF_CODE_SCHEDULE__HOUR": str(HOUR),
        "ADVENT_OF_CODE_SCHEDULE__MINUTE": str(MINUTE),
        "ADVENT_OF_CODE_PATHS__LOGS": str(project_scratch / "logs"),
    }
    for name, setting in overrides.items():
        monkeypatch.setenv(name, setting)
    monkeypatch.setattr(schedule, "fail", stop_schedule)
    settings.cache_clear()
    yield launch_agents
    settings.cache_clear()


def use_launchctl(monkeypatch: pytest.MonkeyPatch, launchctl: FakeLaunchctl) -> FakeLaunchctl:
    """Install the fake launchctl; returns it."""
    monkeypatch.setattr(schedule, "run_in_root", launchctl)
    return launchctl


@pytest.mark.unit
@pytest.mark.usefixtures("agents")
def test_job_runs_nightly_in_the_project(monkeypatch: pytest.MonkeyPatch) -> None:
    """The job runs `uv run advent-of-code-nightly` in the project at the configured time, uv's folder first on PATH."""
    monkeypatch.setattr("shutil.which", lambda _name: FAKE_UV)
    job = schedule.job_definition()
    extra_folders = settings().schedule.extra_search_path
    search_path = os.pathsep.join([str(Path(FAKE_UV).parent), *extra_folders])
    assert job["ProgramArguments"] == [FAKE_UV, "run", "advent-of-code-nightly"]
    assert job["Label"] == LABEL
    assert job["WorkingDirectory"] == str(project_root())
    assert job["StartCalendarInterval"] == {"Hour": HOUR, "Minute": MINUTE}
    assert job["EnvironmentVariables"] == {"PATH": search_path}


@pytest.mark.unit
@pytest.mark.usefixtures("agents")
def test_without_uv_there_is_no_job(monkeypatch: pytest.MonkeyPatch) -> None:
    """No uv on PATH stops with a message instead of writing a job that cannot start."""
    monkeypatch.setattr("shutil.which", lambda _name: None)
    with pytest.raises(ScheduleStoppedError, match="uv not found"):
        schedule.job_definition()


@pytest.mark.functional
def test_install_writes_and_loads_the_plist(
    agents: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Install writes the plist into LaunchAgents, unloads any old copy, then bootstraps it in the user's domain."""
    launchctl = use_launchctl(monkeypatch, FakeLaunchctl())
    schedule.install()
    plist = agents / f"{LABEL}.plist"
    assert schedule.plist_path() == plist
    assert plistlib.loads(plist.read_bytes())["Label"] == LABEL
    assert launchctl.subcommands() == ["bootout", "bootstrap"]
    domain = f"gui/{os.getuid()}"
    assert launchctl.commands[-1] == ("launchctl", "bootstrap", domain, str(plist))
    assert capsys.readouterr().out.strip() == f"installed {plist.name}: daily at 06:05"


@pytest.mark.functional
@pytest.mark.usefixtures("agents")
def test_refused_bootstrap_stops_install(monkeypatch: pytest.MonkeyPatch) -> None:
    """When launchd refuses the job, install stops with launchctl's own error."""
    use_launchctl(monkeypatch, FakeLaunchctl(failing=frozenset(("bootstrap",))))
    with pytest.raises(ScheduleStoppedError, match="launchctl said no"):
        schedule.install()


@pytest.mark.functional
def test_uninstall_unloads_and_deletes(
    agents: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Uninstall deletes the plist, then boots the job out by label; a second uninstall is harmless.

    The plist goes first, so a job removing itself (and ended by bootout) never comes back at the next login.
    """
    launchctl = use_launchctl(monkeypatch, FakeLaunchctl())
    schedule.install()
    schedule.uninstall()
    schedule.uninstall()
    assert not (agents / f"{LABEL}.plist").exists()
    assert launchctl.subcommands() == ["bootout", "bootstrap", "bootout", "bootout"]
    job_target = f"gui/{os.getuid()}/{LABEL}"
    assert launchctl.commands[-1] == ("launchctl", "bootout", job_target)
    assert launchctl.plist_seen[-2:] == [False, False]
    assert capsys.readouterr().out.strip().endswith(f"removed {LABEL}.plist")


@pytest.mark.parametrize(("failing", "expected"), STATUS_CASES)
@pytest.mark.functional
@pytest.mark.usefixtures("agents")
def test_status_asks_launchd(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], failing: frozenset[str], expected: str
) -> None:
    """`advent-of-code-schedule status` prints whether launchd knows the job's label."""
    launchctl = use_launchctl(monkeypatch, FakeLaunchctl(failing=failing))
    monkeypatch.setattr("sys.argv", ["advent-of-code-schedule", "status"])
    schedule.main()
    assert capsys.readouterr().out.strip() == expected
    job_target = f"gui/{os.getuid()}/{LABEL}"
    assert launchctl.commands == [("launchctl", "print", job_target)]
