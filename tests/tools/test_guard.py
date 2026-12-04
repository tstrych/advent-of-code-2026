"""The publish guard: per-line secret rules and forbidden paths, fed through a fake git index."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from tools.publishing import guard

pytestmark = pytest.mark.penetration

NOTES = "notes.md"
DASHES = "-" * 5
PLANTED_VALUE = "planted-known-value"
FORBIDDEN_INPUT = "days/day01/input/input.txt"
HEX_PAIRS = 20
SUFFIX_LENGTH = 16
HEX_LIKE = "ab" * HEX_PAIRS
LONG_SUFFIX = "k" * SUFFIX_LENGTH
ENV_FILE = ".env"
ENV_EXAMPLE = ".env.example"


@dataclass(frozen=True)
class FakeGit:
    """Stands in for `git`: these files are staged with this content."""

    staged: dict[str, str]

    def __call__(self, *arguments: str) -> str:
        """Answer `diff --cached --name-only` and `show :path`; nothing else."""
        command, *rest = arguments
        if command == "diff":
            return "\n".join(self.staged)
        if command == "show":
            return self.staged[rest[0].removeprefix(":")]
        return ""


class TestGuard:
    """The publish guard's per-line rules, fed through a fake git index."""

    @pytest.mark.parametrize(
        ("path", "line", "rules"),
        [
            (NOTES, "plain text, nothing to see", []),
            (NOTES, HEX_LIKE, ["hex token"]),
            ("uv.lock", HEX_LIKE, []),
            (".github/workflows/gate.yml", f"uses: owner/action@{HEX_LIKE}", []),
            (".github/workflows/gate.yml", "=".join(("api_key", LONG_SUFFIX)), ["credential assignment"]),
            (NOTES, "".join((DASHES, "BEGIN OPENSSH PRIVATE KEY", DASHES)), ["private key"]),
            (NOTES, "=".join(("api_key", LONG_SUFFIX)), ["credential assignment"]),
            (NOTES, "/".join(("", "Users", "someone", NOTES)), ["home path"]),
            (NOTES, "@".join(("someone", "mail.test")), ["e-mail address"]),
            (NOTES, "bot@users.noreply.github.com, someone@example.com", []),
            (NOTES, f"value {PLANTED_VALUE} here", ["known secret value"]),
        ],
    )
    def test_line_rules(self, monkeypatch: pytest.MonkeyPatch, path: str, line: str, rules: list[str]) -> None:
        """Each rule fires on its own shape and names file and line, never the text."""
        monkeypatch.setattr(guard, "_git", FakeGit({path: f"first line\n{line}\n"}))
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
            ("config/sections/runtime.py", False),
        ],
    )
    def test_env_files(self, path: str, *, forbidden: bool) -> None:
        """Real env files are refused by path; the documented .env.example may be committed."""
        assert guard.is_forbidden(path) is forbidden

    def test_env_example_is_committable_but_scanned(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """.env.example passes the path check yet a real secret value inside it is still caught."""
        example = "# AOC_AOC__YEAR=2026\n"
        monkeypatch.setattr(guard, "_git", FakeGit({ENV_EXAMPLE: example, ENV_FILE: example}))
        monkeypatch.setattr(guard, "known_secrets", list)
        assert [str(finding) for finding in guard.scan()[0]] == [f"{ENV_FILE}:0 forbidden file"]
        monkeypatch.setattr(guard, "_git", FakeGit({ENV_EXAMPLE: f"{example}AOC_AOC__SESSION={PLANTED_VALUE}\n"}))
        monkeypatch.setattr(guard, "known_secrets", lambda: [PLANTED_VALUE])
        assert [str(finding) for finding in guard.scan()[0]] == [f"{ENV_EXAMPLE}:2 known secret value"]

    def test_forbidden_file(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Puzzle inputs are blocked by path, whatever they contain."""
        monkeypatch.setattr(guard, "_git", FakeGit({FORBIDDEN_INPUT: "1\n2\n"}))
        monkeypatch.setattr(guard, "known_secrets", list)
        findings, _ = guard.scan()
        assert [str(finding) for finding in findings] == [f"{FORBIDDEN_INPUT}:0 forbidden file"]
