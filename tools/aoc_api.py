"""Talk to adventofcode.com (input, puzzle text, submit).

  aoc input DAY                 -> days/dayNN/input.txt (cached, fetched once)
  aoc puzzle DAY                -> days/dayNN/puzzle.md (re-fetch after part 1 to get part 2)
  aoc submit DAY PART ANSWER    -> right / too high / too low / wait; remembers bad guesses

Auth: env AOC_SESSION, file ~/.config/aoc/session, or macOS Keychain item 'aoc-session'
(the `session` cookie value).
Year: env AOC_YEAR (default 2026). AoC asks automated tools to identify themselves:
set AOC_USER_AGENT, e.g. "github.com/<you>/aoc by <your contact>".
Inputs and puzzle text must not be committed publicly (both are .gitignored).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Mapping
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from tools.common import day_dir, load_answers, save_answers

YEAR = int(os.environ.get("AOC_YEAR", "2026"))
USER_AGENT = os.environ.get("AOC_USER_AGENT", "personal-aoc-helper (python urllib)")
KEYCHAIN_SERVICE = "aoc-session"
HTTP_TIMEOUT_S = 30
CHARS_PER_TOKEN = 4
RATE_LIMITED = "rate limited"

OPEN_MARKDOWN = (
    ("h2", "\n## "),
    ("p", "\n"),
    ("li", "\n- "),
    ("em", "**"),
    ("pre", "\n```\n"),
)
CLOSE_MARKDOWN = (("h2", "\n"), ("p", "\n"), ("em", "**"), ("pre", "```\n"))
VERDICTS = (
    ("That's the right answer", "right"),
    ("too high", "too high"),
    ("too low", "too low"),
    ("Did you already complete it", "already solved"),
)


@dataclass(frozen=True)
class Attempt:
    """One submitted answer; stored in days/dayNN/attempts.json as {"part", "answer", "result", "at"}."""

    part: int
    answer: str
    verdict: str
    at: str


def find_session() -> str | None:
    """AoC session cookie from env AOC_SESSION, ~/.config/aoc/session, or Keychain item 'aoc-session'."""
    from_env = os.environ.get("AOC_SESSION")
    if from_env:
        return from_env
    cookie_file = Path.home() / ".config" / "aoc" / "session"
    if cookie_file.exists():
        return cookie_file.read_text().strip() or None
    return keychain(KEYCHAIN_SERVICE)


def session() -> str:
    """The session cookie, or exit with setup instructions."""
    cookie = find_session()
    if cookie is None:
        sys.exit("no AoC session: set AOC_SESSION, ~/.config/aoc/session, or keychain item 'aoc-session'")
    return cookie


def keychain(service: str) -> str | None:
    """Password of a macOS Keychain generic-password item, or None if missing/empty."""
    lookup = subprocess.run(
        ["security", "find-generic-password", "-s", service, "-w"],
        capture_output=True,
        text=True,
    )
    if lookup.returncode != 0:
        return None
    return lookup.stdout.strip() or None


def request(path: str, form: Mapping[str, str | int] | None = None) -> str:
    """GET (or POST `form`) https://adventofcode.com/YEAR/path with the session cookie."""
    http_request = Request(
        f"https://adventofcode.com/{YEAR}/{path}",
        data=urlencode(form).encode() if form else None,
        headers={"Cookie": f"session={session()}", "User-Agent": USER_AGENT},
    )
    with urlopen(http_request, timeout=HTTP_TIMEOUT_S) as response:
        page: bytes = response.read()
    return page.decode()


class Article2Md(HTMLParser):
    """Minimal <article> -> markdown. Keeps <pre> blocks (examples) and <em> (often the expected answer)."""

    def __init__(self) -> None:
        super().__init__()
        self.out: list[str] = []
        self.depth = 0
        self.in_pre = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Emit the opening markdown for a tag inside an <article>."""
        if tag == "article":
            self.depth += 1
        if not self.depth:
            return
        self.out.append(self._markdown(tag, OPEN_MARKDOWN))
        self.in_pre |= tag == "pre"

    def handle_endtag(self, tag: str) -> None:
        """Emit the closing markdown for a tag inside an <article>."""
        if not self.depth:
            return
        if tag == "pre":
            self.in_pre = False
        self.out.append(self._markdown(tag, CLOSE_MARKDOWN))
        if tag == "article":
            self.depth -= 1

    def handle_data(self, text: str) -> None:
        """Keep text that is inside an <article>."""
        if self.depth:
            self.out.append(text)

    def _markdown(self, tag: str, table: tuple[tuple[str, str], ...]) -> str:
        """Markdown for a tag; inline <code> becomes `backticks`, except inside a fenced <pre> block."""
        if tag == "code":
            return "" if self.in_pre else "`"
        return dict(table).get(tag, "")


def cmd_input(day: int) -> None:
    """Fetch the personal input once into days/dayNN/input.txt."""
    input_path = day_dir(day) / "input.txt"
    if input_path.exists() and input_path.read_text().strip():
        print(f"cached {input_path.relative_to(day_dir(day).parent.parent)}")
        return
    input_path.write_text(request(f"day/{day}/input"))
    print(f"saved input ({len(input_path.read_text())} chars) — use `uv run aoc-peek {day}`, don't cat it")


def cmd_puzzle(day: int) -> None:
    """Fetch the puzzle text (all parts unlocked so far) into days/dayNN/puzzle.md."""
    converter = Article2Md()
    converter.feed(request(f"day/{day}"))
    markdown = re.sub(r"\n{3,}", "\n\n", "".join(converter.out)).strip()
    markdown = f"{markdown}\n"
    (day_dir(day) / "puzzle.md").write_text(markdown)
    parts = markdown.count("\n## ") + markdown.startswith("## ")
    plural = "s" if parts > 1 else ""
    print(f"saved puzzle.md ({parts} part{plural}, ~{len(markdown) // CHARS_PER_TOKEN} tokens)")


class AttemptLog:
    """Answers submitted so far for one day (days/dayNN/attempts.json, both parts)."""

    def __init__(self, day: int) -> None:
        self.path = day_dir(day) / "attempts.json"
        stored = json.loads(self.path.read_text()) if self.path.exists() else []
        self.attempts = [self._from_json(row) for row in stored]

    def for_part(self, part: int) -> list[Attempt]:
        """Earlier attempts for one part, oldest first."""
        return [attempt for attempt in self.attempts if attempt.part == part]

    def refusal(self, part: int, answer: str) -> str | None:
        """Why `answer` must not be sent (repeated or impossible guess), or None if it may be."""
        for earlier in self.for_part(part):
            if earlier.answer == answer:
                return f"rejected: already tried {answer} ({earlier.verdict})"
            if self._contradicts(answer, earlier):
                return f"rejected: {answer} impossible, {earlier.answer} was {earlier.verdict}"
        return None

    def record(self, part: int, answer: str, verdict: str) -> None:
        """Append a verdict and save the log."""
        self.attempts.append(Attempt(part, answer, verdict, time.strftime("%Y-%m-%d %H:%M:%S")))
        stored = [self._to_json(attempt) for attempt in self.attempts]
        self.path.write_text(f"{json.dumps(stored, indent=1)}\n")

    def _contradicts(self, answer: str, earlier: Attempt) -> bool:
        """True if `answer` is impossible given an earlier "too high"/"too low" verdict."""
        numbers = (answer.lstrip("-"), earlier.answer.lstrip("-"))
        if not all(number.isdigit() for number in numbers):
            return False
        guess, previous = int(answer), int(earlier.answer)
        if earlier.verdict == "too high":
            return guess >= previous
        return earlier.verdict == "too low" and guess <= previous

    def _to_json(self, attempt: Attempt) -> dict[str, str | int]:
        """The attempts.json row (key order and the "result" key kept for existing files)."""
        return {
            "part": attempt.part,
            "answer": attempt.answer,
            "result": attempt.verdict,
            "at": attempt.at,
        }

    def _from_json(self, row: dict[str, str | int]) -> Attempt:
        """Parse one attempts.json row."""
        return Attempt(
            part=int(row["part"]),
            answer=str(row["answer"]),
            verdict=str(row["result"]),
            at=str(row["at"]),
        )


def _verdict(html: str) -> str:
    """Classify AoC's reply page: the first VERDICTS marker found in the <article> text, else "wrong"."""
    article = re.search(r"<article>(.*?)</article>", html, re.DOTALL)
    reply = re.sub(r"<[^>]+>", "", article.group(1)) if article else html
    if "answer too recently" in reply:
        wait = re.search(r"You have (.*?) left", reply)
        return f"{RATE_LIMITED}: {wait.group(1) if wait else '?'}"
    return next((verdict for marker, verdict in VERDICTS if marker in reply), "wrong")


def submit(day: int, part: int, answer: str) -> str:
    """Submit an answer unless attempts.json proves it wrong (saves a lockout minute).

    Returns: right | too high | too low | wrong | already solved | rejected: ... | rate limited: ...
    A right answer is saved to answers.json (input.txt pN), so it becomes a regression test.
    """
    attempt_log = AttemptLog(day)
    refusal = attempt_log.refusal(part, answer)
    if refusal:
        return refusal
    verdict = _verdict(request(f"day/{day}/answer", {"level": part, "answer": answer}))
    if verdict.startswith(RATE_LIMITED):
        return verdict
    attempt_log.record(part, answer, verdict)
    if verdict == "right":
        answers = load_answers(day)
        answers.setdefault("input.txt", {})[f"p{part}"] = answer
        save_answers(day, answers)
    return verdict


def main() -> None:
    """CLI entry point: aoc input|puzzle DAY, aoc submit DAY PART ANSWER."""
    arguments = sys.argv[1:]
    if len(arguments) < 2:
        sys.exit(__doc__)
    command, day = arguments[0], int(arguments[1])
    rest = arguments[2:]
    day_dir(day).mkdir(parents=True, exist_ok=True)
    if command == "input":
        cmd_input(day)
    elif command == "puzzle":
        cmd_puzzle(day)
    elif command == "submit" and len(rest) >= 2:
        part, answer = int(rest[0]), rest[1]
        previous = len(AttemptLog(day).for_part(part))
        verdict = submit(day, part, answer)
        print(f"day{day:02d} p{part} {answer}: {verdict} (previous attempts: {previous})")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
