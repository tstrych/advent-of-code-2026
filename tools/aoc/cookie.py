"""Where the AoC session cookie comes from: settings (AOC_AOC__SESSION), the session file, or the Keychain."""

from __future__ import annotations

from config.settings import settings
from tools.process import run_in_root
from tools.runtime import fail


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


def session() -> str:
    """The session cookie, or exit with setup instructions."""
    try:
        return find_session()
    except NoSessionError as missing:
        fail(str(missing))


def keychain_session(service: str) -> str:
    """Password of a macOS Keychain generic-password item; NoSessionError when it is missing or empty."""
    lookup = run_in_root(["security", "find-generic-password", "-s", service, "-w"])
    password = lookup.stdout.strip()
    if not (lookup.succeeded and password):
        aoc = settings().aoc
        raise NoSessionError(f"no AoC session: set AOC_AOC__SESSION, {aoc.session_file}, or keychain item '{service}'")
    return password
