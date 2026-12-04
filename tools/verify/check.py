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
from dataclasses import dataclass, field
from typing import ClassVar

from config.settings import project_root, settings
from tools.answers import Answer, PartAnswers, load_answers
from tools.day_files import input_dir, solution_dir
from tools.runner import Answered, Crashed, RunOutcome, TimedOut, Todo, run_part
from tools.runtime import exit_with
from tools.verify.run import DiffVerdict


@dataclass(frozen=True)
class CheckOptions:
    """What to run for each day."""

    parts: ClassVar[tuple[int, ...]] = (1, 2)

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


@dataclass
class DayCheck:
    """Collected one-line entries for a day and whether everything passed."""

    entries: list[str] = field(default_factory=list)
    passed: bool = True

    def add(self, entry: str, *, failed: bool = False) -> None:
        """Record an entry ("" = nothing worth printing); a failure flips the day to FAIL."""
        if entry:
            self.entries.append(entry)
        if failed:
            self.passed = False

    def line(self, day: int) -> str:
        """The token-cheap summary: `dayNN PASS | item | item`."""
        status = "PASS" if self.passed else "FAIL"
        return " | ".join([f"day{day:02d} {status}", *self.entries])


def _verified_entry(tag: str, outcome: Answered, want: Answer, *, show_pass: bool) -> tuple[str, bool]:
    """Compare an answer with the expectation: (entry, failed)."""
    if str(want) != outcome.answer:
        return f"{tag} FAIL got {outcome.answer} want {want}", True
    return (f"{tag} ok {outcome.seconds:.2f}s" if show_pass else ""), False


def _part_entry(
    file_run: FileRun,
    key: str,
    outcome: RunOutcome,
    expected: PartAnswers,
    options: CheckOptions,
) -> tuple[str, bool]:
    """(entry, failed) for one part's outcome on one file; a part without a recorded answer shows `tag=X?`."""
    tag = f"{file_run.label}.{key}"
    match outcome:
        case TimedOut():
            return f"{tag} SLOW >{file_run.limit:g}s", True
        case Crashed(error=error):
            return f"{tag} ERR {error}", True
        case Todo():
            shown = key in expected or options.verbose
            return (f"{tag} TODO" if shown else ""), False
        case Answered() if key not in expected:
            return f"{tag}={outcome.answer}? {outcome.seconds:.2f}s", False
        case Answered():
            show_pass = options.verbose or file_run.is_input
            return _verified_entry(tag, outcome, expected[key], show_pass=show_pass)


def _check_file(day: int, filename: str, expected: PartAnswers, options: CheckOptions, report: DayCheck) -> None:
    """Run both parts on one input file and record the outcomes; example parts without an answer are skipped."""
    file_run = FileRun.of(filename, options)
    for part in options.parts:
        key = f"p{part}"
        if key in expected or file_run.is_input:
            outcome = run_part(day, part, filename, file_run.limit)
            entry, failed = _part_entry(file_run, key, outcome, expected, options)
            report.add(entry, failed=failed)


def _diff_entry(part: int, outcome: RunOutcome) -> tuple[str, bool]:
    """(entry, failed) for one brute-vs-fast run; a todo or timed-out diff prints nothing."""
    match outcome:
        case Answered(answer=DiffVerdict.MISMATCH, note=note):
            return f"diff.p{part} {note}", True
        case Answered(answer=DiffVerdict.OK):
            return f"diff.p{part} ok", False
        case Crashed(error=error):
            return f"diff.p{part} ERR {error}", True
        case _:
            return "", False


def _check_diff(day: int, report: DayCheck) -> None:
    """Brute force vs fast solution on random small inputs (needs gen + bruteN)."""
    for part in CheckOptions.parts:
        outcome = run_part(day, part, "-", settings().limits.diff_timeout_s, mode="diff")
        entry, failed = _diff_entry(part, outcome)
        report.add(entry, failed=failed)


def check_day(day: int, options: CheckOptions) -> bool:
    """Check one day, print its summary line and return whether it passed."""
    folder = input_dir(day)
    if not (solution_dir(day) / "solve.py").exists():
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


def _all_days() -> list[int]:
    days_root = project_root() / settings().paths.days
    return [int(folder.name.removeprefix("day")) for folder in sorted(days_root.glob("day[0-9][0-9]"))]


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
    days = _all_days() if args.all and not args.days else args.days
    if not days:
        parser.error("give a day or --all")
    options = CheckOptions(examples_only=args.examples, diff=args.diff, timeout=args.timeout, verbose=args.verbose)
    outcomes = [check_day(day, options) for day in days]
    exit_with(0 if all(outcomes) else 1)


if __name__ == "__main__":
    main()
