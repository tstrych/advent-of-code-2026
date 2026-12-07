"""The commands the Claude Code hook (.claude/hooks/quality_hooks.py) runs, and how their failures are reported."""

from __future__ import annotations

from typing import NamedTuple

from tools.process import Expired, run_in_root_within


class Check(NamedTuple):
    """One command the hook runs, its time limit, and the hint shown to Claude when it fails."""

    command: list[str]
    timeout_s: float
    hint: str


def run_check(command: list[str], timeout: float) -> tuple[int, str]:
    """Run in the project root; return (exit code, combined output), a timeout counting as a failure."""
    completed = run_in_root_within(command, timeout)
    if isinstance(completed, Expired):
        return 1, " ".join([*command[1:3], "hook timeout"])
    return completed.status, completed.output.strip()


def failed(checks: tuple[Check, ...]) -> list[tuple[str, str]]:
    """Run each check; (output, hint) of every one that failed."""
    outcomes = ((run_check(check.command, check.timeout_s), check.hint) for check in checks)
    return [(output, hint) for (exit_code, output), hint in outcomes if exit_code]


def failures(checks: tuple[Check, ...]) -> list[str]:
    """Each failed check's whole output, then its hint."""
    return [line for output, hint in failed(checks) for line in (output, hint)]


def failure_tails(checks: tuple[Check, ...], keep_chars: int) -> list[str]:
    """Each failed check's last `keep_chars` characters of output, then its hint."""
    tails = ((output[-keep_chars:], hint) for output, hint in failed(checks))
    return [line for tail_and_hint in tails for line in tail_and_hint]
