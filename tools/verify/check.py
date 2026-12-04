"""The one verification command. Prints ONE line per day; exit 1 on any failure.

  check.py 5                 example + real input + regression for day 5
  check.py 5 --examples      examples only (fast; used after every edit)
  check.py 5 --diff          also brute-vs-fast on random small inputs
  check.py --all             regression over every day
  check.py 5 -v              also show passing items

Statuses: ok | FAIL got X want Y | TODO (raised NotImplementedError) | SLOW >Ns | ERR msg
Real-input answers without a recorded answer are shown as `=X?` (unverified, not a failure).
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from config.settings import settings
from lib.answer import Answer
from tools.answers import Part, PartAnswers, load_answers
from tools.day_files import existing_days, input_dir, solution_files
from tools.runner.launch import run_part
from tools.runner.wire import Answered, Crashed, RunOutcome, TimedOut, Todo
from tools.runtime import exit_with
from tools.verify.run import DiffVerdict


@dataclass(frozen=True)
class CheckOptions:
    """What to run for each day."""

    examples_only: bool
    diff: bool
    timeout: float
    verbose: bool


@dataclass(frozen=True)
class FileRun:
    """One input file being checked: its report label, whether it is the real input, and its time limit."""

    label: str
    is_input: bool
    limit: float

    @classmethod
    def of(cls, filename: str, options: CheckOptions) -> FileRun:
        """Examples are tiny, so they get at most the example hang timeout before counting as a hang."""
        is_input = filename == settings().paths.input_file
        label = "in" if is_input else filename.removesuffix(".txt").replace("example", "ex")
        limit = options.timeout if is_input else min(options.timeout, settings().limits.example_hang_timeout_s)
        return cls(label, is_input, limit)


@dataclass(frozen=True)
class Entry:
    """One item of a day's summary line; a failed one flips the day to FAIL."""

    text: str
    failed: bool = False


@dataclass
class DayCheck:
    """Collected one-line entries for a day and whether everything passed."""

    entries: list[Entry] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """No entry failed."""
        return not any(entry.failed for entry in self.entries)

    def add(self, entries: Iterable[Entry]) -> None:
        """Record these entries (a part with nothing worth printing yields none)."""
        self.entries.extend(entries)

    def line(self, day: int) -> str:
        """The token-cheap summary: `dayNN PASS | item | item`."""
        status = "PASS" if self.passed else "FAIL"
        texts = [entry.text for entry in self.entries]
        return " | ".join([f"day{day:02d} {status}", *texts])


def _verified_entries(tag: str, outcome: Answered, want: Answer, *, show_pass: bool) -> Iterator[Entry]:
    """A FAIL entry when the answer differs from the expectation, an ok entry only when passes are shown."""
    if str(want) != outcome.answer:
        yield Entry(f"{tag} FAIL got {outcome.answer} want {want}", failed=True)
    elif show_pass:
        yield Entry(f"{tag} ok {outcome.seconds:.2f}s")


def _part_entries(
    file_run: FileRun,
    key: str,
    outcome: RunOutcome,
    expected: PartAnswers,
    options: CheckOptions,
) -> Iterator[Entry]:
    """The entries for one part's outcome on one file; a part without a recorded answer shows `tag=X?`."""
    tag = f"{file_run.label}.{key}"
    match outcome:
        case TimedOut():
            yield Entry(f"{tag} SLOW >{file_run.limit:g}s", failed=True)
        case Crashed(error=error):
            yield Entry(f"{tag} ERR {error}", failed=True)
        case Todo() if key in expected or options.verbose:
            yield Entry(f"{tag} TODO")
        case Todo():
            return
        case Answered() if key not in expected:
            yield Entry(f"{tag}={outcome.answer}? {outcome.seconds:.2f}s")
        case Answered():
            show_pass = options.verbose or file_run.is_input
            yield from _verified_entries(tag, outcome, expected[key], show_pass=show_pass)


def _check_file(day: int, filename: str, expected: PartAnswers, options: CheckOptions, report: DayCheck) -> None:
    """Run both parts on one input file and record the outcomes; example parts without an answer are skipped."""
    file_run = FileRun.of(filename, options)
    for part in Part:
        key = part.key
        if key in expected or file_run.is_input:
            outcome = run_part(day, part, filename, file_run.limit)
            report.add(_part_entries(file_run, key, outcome, expected, options))


def _diff_entries(part: Part, outcome: RunOutcome) -> Iterator[Entry]:
    """The entry for one brute-vs-fast run; a todo or timed-out diff yields none."""
    match outcome:
        case Answered(answer=DiffVerdict.MISMATCH, notes=notes):
            yield Entry(f"diff.{part.key} {'; '.join(notes)}", failed=True)
        case Answered(answer=DiffVerdict.OK):
            yield Entry(f"diff.{part.key} ok")
        case Crashed(error=error):
            yield Entry(f"diff.{part.key} ERR {error}", failed=True)
        case _:
            return


def _check_diff(day: int, report: DayCheck) -> None:
    """Brute force vs fast solution on random small inputs (needs gen + bruteN)."""
    for part in Part:
        outcome = run_part(day, part, "-", settings().limits.diff_timeout_s, mode="diff")
        report.add(_diff_entries(part, outcome))


def check_day(day: int, options: CheckOptions) -> bool:
    """Check one day, print its summary line and return whether it passed."""
    folder = input_dir(day)
    if not solution_files(day).solve.exists():
        print(f"day{day:02d} missing")
        return False
    report = DayCheck()
    for filename, expected in load_answers(day).items():
        if filename == settings().paths.input_file and options.examples_only:
            continue
        puzzle_file = folder / filename
        if puzzle_file.exists() and puzzle_file.read_text().strip():
            _check_file(day, filename, expected, options, report)
    if options.diff:
        _check_diff(day, report)
    print(report.line(day))
    return report.passed


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("days", nargs="*", type=int)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--examples", action="store_true")
    parser.add_argument("--diff", action="store_true")
    parser.add_argument("--timeout", type=float, default=settings().limits.part_timeout_s)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    days = existing_days() if args.all and not args.days else args.days
    if not days:
        parser.error("give a day or --all")
    options = CheckOptions(examples_only=args.examples, diff=args.diff, timeout=args.timeout, verbose=args.verbose)
    outcomes = [check_day(day, options) for day in days]
    exit_with(0 if all(outcomes) else 1)


if __name__ == "__main__":
    main()
