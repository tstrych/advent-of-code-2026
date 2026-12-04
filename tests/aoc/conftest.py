"""A fake adventofcode.com: urlopen replaced by a recorder serving canned pages, and a fake session cookie."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from urllib.request import Request

import pytest

from config.settings import settings
from tools.aoc import api

FAKE_COOKIE = "fake-session-cookie"


@dataclass
class FakeAoc:
    """Serves `pages` by path below the year's URL and records every request it was sent."""

    pages: dict[str, str] = field(default_factory=dict)
    requests: list[Request] = field(default_factory=list)

    def __call__(self, request: Request, timeout: float) -> io.BytesIO:
        """The canned page for the request's path, as urlopen's response; KeyError for a path not planted."""
        self.requests.append(request)
        assert timeout == settings().aoc.http_timeout_s
        return io.BytesIO(self.pages[path_of(request)].encode())

    def paths(self) -> list[str]:
        """The paths requested so far, in order."""
        return [path_of(request) for request in self.requests]


def year_url() -> str:
    """https://adventofcode.com/YEAR/ for the configured year."""
    year = settings().aoc.year
    return f"https://adventofcode.com/{year}/"


def path_of(request: Request) -> str:
    """The request's path below the year's URL."""
    return request.full_url.removeprefix(year_url())


@pytest.fixture
def fake_aoc(monkeypatch: pytest.MonkeyPatch) -> FakeAoc:
    """Urlopen and find_session of tools.aoc.api replaced: no network, no real cookie is ever read."""
    server = FakeAoc()
    monkeypatch.setattr(api, "urlopen", server)
    monkeypatch.setattr(api, "find_session", lambda: FAKE_COOKIE)
    return server
