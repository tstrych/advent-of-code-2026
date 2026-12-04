"""Where the AoC session cookie comes from: settings (AOC_AOC__SESSION), the session file, or the Keychain."""

from __future__ import annotations

import subprocess

from config.settings import settings
from tools.runtime import fail


def find_session() -> str:
    """AoC session cookie from settings, the session file, or the Keychain; "" when none is configured."""
    aoc = settings().aoc
    from_settings = aoc.session.get_secret_value()
    if from_settings:
        return from_settings
    cookie_file = aoc.session_file.expanduser()
    if cookie_file.exists():
        return cookie_file.read_text().strip()
    return keychain(aoc.keychain_service)


def session() -> str:
    """The session cookie, or exit with setup instructions."""
    cookie = find_session()
    if not cookie:
        aoc = settings().aoc
        fail(f"no AoC session: set AOC_AOC__SESSION, {aoc.session_file}, or keychain item '{aoc.keychain_service}'")
    return cookie


def keychain(service: str) -> str:
    """Password of a macOS Keychain generic-password item, or "" if missing/empty."""
    lookup = subprocess.run(
        ["security", "find-generic-password", "-s", service, "-w"],
        capture_output=True,
        text=True,
        check=False,
    )
    if lookup.returncode != 0:
        return ""
    return lookup.stdout.strip()
