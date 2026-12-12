"""The publish guard: per-line secret rules and forbidden paths, fed through a fake git index.

This file is one of settings().guard.fixture_paths, so its secret-shaped literals are written out plainly.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from config.settings import settings
from lib.records import Record
from tools.process import Completed
from tools.publishing import guard

pytestmark = pytest.mark.penetration

NOTES = "notes.md"
PLANTED_VALUE = "planted-known-value"
FORBIDDEN_INPUT = "days/day01/input/input.txt"
HEX_LIKE = "abababababababababababababababababababab"
PRIVATE_KEY = "-----BEGIN OPENSSH PRIVATE KEY-----"
CREDENTIAL = "api_key=kkkkkkkkkkkkkkkk"
HOME_PATH = "/Users/someone/notes.md"
MAIL_ADDRESS = "someone@mail.test"
THIS_FIXTURE = "tests/tools/test_guard.py"
ENV_FILE = ".env"
ENV_EXAMPLE = ".env.example"


class FakeGit(Record):
    """Stands in for `git`: these files are staged with this content."""

    staged: dict[str, str]

    def __call__(self, *arguments: str) -> Completed:
        """Answer `diff --cached --name-only` and `show :path`; nothing else."""
        return Completed(command=arguments, status=0, stdout=self._stdout(*arguments), stderr="")

    def _stdout(self, command: str, *rest: str) -> str:
        if command == "diff":
            return "\n".join(self.staged)
        if command == "show":
            return self.staged[rest[0].removeprefix(":")]
        return ""


def scan_staged(monkeypatch: pytest.MonkeyPatch, staged: dict[str, str], secrets: list[str]) -> list[str]:
    """The guard's findings, as text, for these staged files and this machine's known secret values."""
    monkeypatch.setattr(guard, "git", FakeGit(staged=staged))
    monkeypatch.setattr(guard, "known_secrets", lambda: secrets)
    return [str(finding) for finding in guard.scan()[0]]


@pytest.fixture
def forbidden_input_as_fixture(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Settings that (wrongly) list a puzzle input among the guard's fixtures."""
    monkeypatch.setenv("ADVENT_OF_CODE_GUARD__FIXTURE_PATHS", f'["{FORBIDDEN_INPUT}"]')
    settings.cache_clear()
    yield
    settings.cache_clear()


class TestGuard:
    """The publish guard's per-line rules, fed through a fake git index."""

    @pytest.mark.parametrize(
        ("path", "line", "rules"),
        [
            (NOTES, "plain text, nothing to see", []),
            (NOTES, HEX_LIKE, ["hex token"]),
            ("uv.lock", HEX_LIKE, []),
            (".github/workflows/gate.yml", f"uses: owner/action@{HEX_LIKE}", []),
            (".github/workflows/gate.yml", CREDENTIAL, ["credential assignment"]),
            (NOTES, PRIVATE_KEY, ["private key"]),
            (NOTES, CREDENTIAL, ["credential assignment"]),
            (NOTES, HOME_PATH, ["home path"]),
            (NOTES, MAIL_ADDRESS, ["e-mail address"]),
            (NOTES, "bot@users.noreply.github.com, someone@example.com", []),
            (NOTES, f"value {PLANTED_VALUE} here", ["known secret value"]),
        ],
    )
    def test_line_rules(self, monkeypatch: pytest.MonkeyPatch, path: str, line: str, rules: list[str]) -> None:
        """Each rule fires on its own shape and names file and line, never the text."""
        monkeypatch.setattr(guard, "git", FakeGit(staged={path: f"first line\n{line}\n"}))
        monkeypatch.setattr(guard, "known_secrets", lambda: [PLANTED_VALUE])
        findings, checked = guard.scan()
        assert checked == 1
        assert [finding.rule for finding in findings] == rules
        assert all(str(finding) == f"{path}:2 {finding.rule}" for finding in findings)

    @pytest.mark.parametrize(
        ("path", "forbidden"),
        [
            (ENV_FILE, True),
            (".env.local", True),
            ("config/smtp.env", True),
            (ENV_EXAMPLE, False),
            ("config/sections/solving.py", False),
        ],
    )
    def test_env_files(self, path: str, *, forbidden: bool) -> None:
        """Real env files are refused by path; the documented .env.example may be committed."""
        assert guard.is_forbidden(path) is forbidden

    def test_env_example_is_committable_but_scanned(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """.env.example passes the path check yet a real secret value inside it is still caught."""
        example = "# ADVENT_OF_CODE_WEBSITE__YEAR=2026\n"
        staged = {ENV_EXAMPLE: example, ENV_FILE: example}
        assert scan_staged(monkeypatch, staged, []) == [f"{ENV_FILE} forbidden file"]
        with_secret = {ENV_EXAMPLE: f"{example}ADVENT_OF_CODE_WEBSITE__SESSION={PLANTED_VALUE}\n"}
        assert scan_staged(monkeypatch, with_secret, [PLANTED_VALUE]) == [f"{ENV_EXAMPLE}:2 known secret value"]

    def test_forbidden_file(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Puzzle inputs are blocked by path, whatever they contain."""
        assert scan_staged(monkeypatch, {FORBIDDEN_INPUT: "1\n2\n"}, []) == [f"{FORBIDDEN_INPUT} forbidden file"]


class TestFixturePaths:
    """settings().guard.fixture_paths spare the guard's own tests the shape rules, and nothing more."""

    @pytest.mark.parametrize("line", [HEX_LIKE, PRIVATE_KEY, CREDENTIAL, HOME_PATH, MAIL_ADDRESS])
    def test_only_listed_files_are_spared(self, monkeypatch: pytest.MonkeyPatch, line: str) -> None:
        """Secret-shaped text passes in a listed fixture; the same text in any other test file is blocked."""
        copy = "tests/tools/test_guard_copy.py"
        findings = scan_staged(monkeypatch, {THIS_FIXTURE: f"{line}\n", copy: f"{line}\n"}, [])
        assert findings
        assert all(finding.startswith(f"{copy}:1 ") for finding in findings)

    def test_real_secrets_are_still_blocked(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A real secret value of this machine is caught even inside a fixture."""
        findings = scan_staged(monkeypatch, {THIS_FIXTURE: f"value {PLANTED_VALUE}\n"}, [PLANTED_VALUE])
        assert findings == [f"{THIS_FIXTURE}:1 known secret value"]

    @pytest.mark.usefixtures("forbidden_input_as_fixture")
    def test_path_rules_still_apply(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Listing a forbidden path as a fixture does not make it committable."""
        findings = scan_staged(monkeypatch, {FORBIDDEN_INPUT: f"{HEX_LIKE}\n"}, [])
        assert findings == [f"{FORBIDDEN_INPUT} forbidden file"]
