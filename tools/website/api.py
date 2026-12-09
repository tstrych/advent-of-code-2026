"""Talk to adventofcode.com (input, puzzle text, submit).

  advent-of-code-site input DAY                 -> days/dayNN/input/input.txt (cached, fetched once)
  advent-of-code-site puzzle DAY                -> days/dayNN/input/puzzle.md (re-fetch after part 1 to get part 2)
  advent-of-code-site submit DAY PART ANSWER    -> right / too high / too low / wait; remembers bad guesses

Auth (the `session` cookie value), first found wins: ADVENT_OF_CODE_WEBSITE__SESSION (environment or .env), the file
settings().website.session_file (~/.config/advent-of-code/session), or the macOS Keychain item
settings().website.keychain_service. Year: ADVENT_OF_CODE_WEBSITE__YEAR. Advent of Code asks automated tools to identify
themselves: set ADVENT_OF_CODE_WEBSITE__USER_AGENT, e.g. "github.com/<you>/advent-of-code by <your contact>". Inputs and
puzzle text must not be committed publicly (both are .gitignored).
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from config.settings import repo_relative, settings
from tools.answers import Part, load_answers, save_answers
from tools.day_files import input_dir, input_files, output_dir
from tools.runtime import fail
from tools.website import reply
from tools.website.article import ArticleToMarkdown
from tools.website.attempts import Allowed, AttemptLog, Outcome, Refused, Verdict
from tools.website.cookie import NoSessionError, find_session


def _url(path: str) -> str:
    return f"https://adventofcode.com/{settings().website.year}/{path}"


def _headers() -> dict[str, str]:
    return {"Cookie": f"session={find_session()}", "User-Agent": settings().website.user_agent}


def _fetch(http_request: Request) -> str:
    """The page, retried after a timeout or a lost connection (`http_attempts`, `http_retry_wait_s` apart).

    Retrying a submit is safe: if the lost try was judged after all, Advent of Code answers "already solved",
    which `submit` settles against the day page.
    """
    website = settings().website
    for attempt in range(1, website.http_attempts + 1):
        try:
            with urlopen(http_request, timeout=website.http_timeout_s) as response:
                page: bytes = response.read()
        except HTTPError:
            raise
        except TimeoutError, ConnectionError, URLError:
            if attempt < website.http_attempts:
                sleep(website.http_retry_wait_s)
        else:
            return page.decode()
    path = http_request.full_url.removeprefix(_url(""))
    raise reply.WebsiteUnreachableError(f"{path} got no answer from Advent of Code in {website.http_attempts} attempts")


def get_page(path: str) -> str:
    """GET https://adventofcode.com/YEAR/path with the session cookie."""
    return _fetch(Request(_url(path), headers=_headers()))


def post_form(path: str, form: Mapping[str, str | int]) -> str:
    """POST `form` to https://adventofcode.com/YEAR/path with the session cookie."""
    encoded_form = urlencode(form).encode()
    return _fetch(Request(_url(path), data=encoded_form, headers=_headers()))


def fetch_input(day: int) -> None:
    """Fetch the personal input once into days/dayNN/input/input.txt."""
    input_path = input_files(day).real_input
    if input_path.exists() and input_path.read_text().strip():
        print(f"cached {repo_relative(input_path)}")
        return
    input_path.write_text(get_page(f"day/{day}/input"))
    size = len(input_path.read_text())
    print(f"saved input ({size} chars) — use `uv run advent-of-code-input-stats {day}`, don't cat it")


def fetch_puzzle(day: int) -> None:
    """Fetch the puzzle text (all parts unlocked so far) into days/dayNN/input/puzzle.md."""
    converter = ArticleToMarkdown()
    converter.feed(get_page(f"day/{day}"))
    markdown = converter.markdown()
    input_files(day).puzzle.write_text(markdown)
    parts = markdown.count("\n## ") + markdown.startswith("## ")
    plural = "s" if parts > 1 else ""
    tokens = len(markdown) // settings().website.chars_per_token
    print(f"saved {settings().paths.puzzle_file} ({parts} part{plural}, ~{tokens} tokens)")


def _judge(attempt_log: AttemptLog, day: int, part: Part, answer: str, *, offline: bool) -> Outcome:
    """Offline: compared with the accepted answer. Else the website's verdict, unless attempts.json refuses it."""
    if offline:
        return attempt_log.offline_verdict(part, answer)
    match attempt_log.refusal(part, answer):
        case Refused() as refused:
            return refused.outcome()
        case Allowed():
            judged = reply.verdict(post_form(f"day/{day}/answer", {"level": part, "answer": answer}))
            if judged.verdict is Verdict.ALREADY_SOLVED:
                return reply.settled(get_page(f"day/{day}"), part, answer)
            return judged


def submit(day: int, part: Part, answer: str, *, offline: bool = False) -> Outcome:
    """Submit an answer unless attempts.json proves it wrong (saves a lockout minute).

    offline=True (re-runs) never contacts Advent of Code: the answer is compared with the one Advent of Code already
    accepted. Returns an Outcome: right | too high | too low | wrong | already solved | rejected (reason) | rate limited
    (wait). A right answer is saved to answers.json (input.txt p1 / p2), so it becomes a regression test.
    """
    attempt_log = AttemptLog(day)
    outcome = _judge(attempt_log, day, part, answer, offline=offline)
    if not outcome.verdict.judged:
        return outcome
    attempt_log.record(part, answer, outcome)
    if outcome.verdict is Verdict.RIGHT:
        answers = load_answers(day)
        answers.setdefault(settings().paths.input_file, {})[part.key] = answer
        save_answers(day, answers)
    return outcome


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="advent-of-code-site", description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    input_command = commands.add_parser("input")
    input_command.set_defaults(run=lambda arguments: fetch_input(arguments.day))
    puzzle_command = commands.add_parser("puzzle")
    puzzle_command.set_defaults(run=lambda arguments: fetch_puzzle(arguments.day))
    for fetch_command in (input_command, puzzle_command):
        fetch_command.add_argument("day", type=int)
    submit_command = commands.add_parser("submit")
    submit_command.set_defaults(run=_submit_and_report)
    submit_command.add_argument("day", type=int)
    submit_command.add_argument("part", type=Part.from_text)
    submit_command.add_argument("answer")
    return parser


def _submit_and_report(arguments: argparse.Namespace) -> None:
    day: int = arguments.day
    part: Part = arguments.part
    answer: str = arguments.answer
    previous = len(AttemptLog(day).for_part(part))
    outcome = submit(day, part, answer)
    print(f"day{day:02d} {part.key} {answer}: {outcome} (previous attempts: {previous})")


def main() -> None:
    """CLI entry point: input|puzzle DAY, submit DAY PART ANSWER; no session cookie stops with how to set one up."""
    arguments = _parser().parse_args()
    day: int = arguments.day
    input_dir(day).mkdir(parents=True, exist_ok=True)
    output_dir(day).mkdir(parents=True, exist_ok=True)
    try:
        arguments.run(arguments)
    except NoSessionError as missing:
        fail(str(missing))


if __name__ == "__main__":
    main()
