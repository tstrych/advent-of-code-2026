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
from tools.common import Answer, PartAnswers, input_dir, load_answers, solution_dir
from tools.runner import RunResult, run_part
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
class DayReport:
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


def _crash_entry(tag: str, outcome: RunResult, limit: float) -> str:
    """Entry for a run that produced no answer at all (killed or raised); "" otherwise."""
    if outcome.get("timeout"):
        return f"{tag} SLOW >{limit:g}s"
    error = outcome.get("err", "")
    return f"{tag} ERR {error}" if error else ""


def _unverified_entry(tag: str, outcome: RunResult, *, verbose: bool) -> str:
    """Entry for a part without a recorded answer: `tag=X?`, or TODO when verbose."""
    if outcome.get("todo"):
        return f"{tag} TODO" if verbose else ""
    return f"{tag}={outcome.get('ans')}? {outcome.get('seconds', 0):.2f}s"


def _verified_entry(tag: str, outcome: RunResult, want: Answer, *, show_pass: bool) -> tuple[str, bool]:
    """Compare an answer with the expectation: (entry, failed)."""
    if outcome.get("todo"):
        return f"{tag} TODO", False
    answer = outcome.get("ans")
    if str(want) != answer:
        return f"{tag} FAIL got {answer} want {want}", True
    return (f"{tag} ok {outcome.get('seconds', 0):.2f}s" if show_pass else ""), False


def _part_entry(
    file_run: FileRun,
    key: str,
    outcome: RunResult,
    expected: PartAnswers,
    options: CheckOptions,
) -> tuple[str, bool]:
    """(entry, failed) for one part's outcome on one file."""
    tag = f"{file_run.label}.{key}"
    crash = _crash_entry(tag, outcome, file_run.limit)
    if crash:
        return crash, True
    if key not in expected:
        return _unverified_entry(tag, outcome, verbose=options.verbose), False
    show_pass = options.verbose or file_run.is_input
    return _verified_entry(tag, outcome, expected[key], show_pass=show_pass)


def _check_file(day: int, filename: str, expected: PartAnswers, options: CheckOptions, report: DayReport) -> None:
    """Run both parts on one input file and record the outcomes; example parts without an answer are skipped."""
    file_run = FileRun.of(filename, options)
    for part in options.parts:
        key = f"p{part}"
        if key in expected or file_run.is_input:
            outcome = run_part(day, part, filename, file_run.limit)
            entry, failed = _part_entry(file_run, key, outcome, expected, options)
            report.add(entry, failed=failed)


def _check_diff(day: int, report: DayReport) -> None:
    """Brute force vs fast solution on random small inputs (needs gen + bruteN)."""
    for part in CheckOptions.parts:
        outcome = run_part(day, part, "-", settings().limits.diff_timeout_s, mode="diff")
        verdict = outcome.get("ans")
        error = outcome.get("err", "")
        if verdict == DiffVerdict.MISMATCH:
            report.add(f"diff.p{part} {outcome.get('note')}", failed=True)
        elif verdict == DiffVerdict.OK:
            report.add(f"diff.p{part} ok")
        elif error:
            report.add(f"diff.p{part} ERR {error}", failed=True)


def check_day(day: int, options: CheckOptions) -> bool:
    """Check one day, print its summary line and return whether it passed."""
    folder = input_dir(day)
    if not (solution_dir(day) / "solve.py").exists():
        print(f"day{day:02d} missing")
        return False
    report = DayReport()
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
    parser.exit(0 if all(outcomes) else 1)


if __name__ == "__main__":
    main()
