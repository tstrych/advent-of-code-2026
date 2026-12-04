"""Where the AoC session cookie comes from: settings (AOC_AOC__SESSION), the session file, or the Keychain."""

from __future__ import annotations

import shutil

from config.settings import settings
from tools.process import run_in_root


class NoSessionError(LookupError):
    """No AoC session cookie in the settings, the session file or the Keychain."""


def find_session() -> str:
    """AoC session cookie from settings, the session file, or the Keychain; NoSessionError when none is set."""
    aoc = settings().aoc
    from_settings = aoc.session.get_secret_value()
    if from_settings:
        return from_settings
    cookie_file = aoc.session_file.expanduser()
    if cookie_file.exists():
        return cookie_file.read_text().strip()
    return keychain_session(aoc.keychain_service)


def keychain_session(service: str) -> str:
    """Password of a macOS Keychain generic-password item; NoSessionError when it is missing or empty.

    Without the Keychain tool (Linux, CI) there is no Keychain, so there is no session to find either.
    """
    aoc = settings().aoc
    missing = NoSessionError(f"no AoC session: set AOC_AOC__SESSION, {aoc.session_file}, or keychain item '{service}'")
    if shutil.which(aoc.keychain_tool) is None:
        raise missing
    lookup = run_in_root([aoc.keychain_tool, "find-generic-password", "-s", service, "-w"])
    password = lookup.stdout.strip()
    if not (lookup.succeeded and password):
        raise missing
    return password
