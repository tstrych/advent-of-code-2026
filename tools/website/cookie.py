"""Where the website session cookie comes from: ADVENT_OF_CODE_WEBSITE__SESSION, the session file, or the Keychain."""

from __future__ import annotations

import shutil

from config.settings import settings
from tools.process import run_in_root


class NoSessionError(LookupError):
    """No Advent of Code session cookie in the settings, the session file or the Keychain."""


def find_session() -> str:
    """The session cookie from settings, the session file, or the Keychain; NoSessionError when none is set."""
    website = settings().website
    from_settings = website.session.get_secret_value()
    if from_settings:
        return from_settings
    cookie_file = website.session_file.expanduser()
    if cookie_file.exists():
        return cookie_file.read_text().strip()
    return keychain_session(website.keychain_service)


def keychain_session(service: str) -> str:
    """Password of a macOS Keychain generic-password item; NoSessionError when it is missing or empty.

    Without the Keychain tool (Linux, CI) there is no Keychain, so there is no session to find either.
    """
    website = settings().website
    missing = NoSessionError(
        f"no Advent of Code session: set ADVENT_OF_CODE_WEBSITE__SESSION, {website.session_file},"
        f" or keychain item '{service}'"
    )
    if shutil.which(website.keychain_tool) is None:
        raise missing
    lookup = run_in_root([website.keychain_tool, "find-generic-password", "-s", service, "-w"])
    password = lookup.stdout.strip()
    if not (lookup.succeeded and password):
        raise missing
    return password
