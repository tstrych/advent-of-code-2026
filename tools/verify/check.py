"""The one verification command. Prints ONE line per day; exit 1 on any failure.

  check.py 5                 example + real input + regression for day 5
  check.py 5 --examples      examples only (fast; used after every edit)
  check.py 5 --diff          also brute-vs-fast on random small inputs
  check.py --all             regression over every day
  check.py 5 -v              also show passing items

Statuses: ok | FAIL got X want Y | TODO (returned None) | SLOW >Ns | ERR msg
Real-input answers without a recorded answer are shown as `=X?` (unverified, not a failure).
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

from tools.common import DAYS, DEFAULT_TIMEOUT, Answer, RunResult, input_dir, load_answers, run_part, solution_dir

PARTS = (1, 2)
INPUT_FILE = "input.txt"
EXAMPLE_HANG_TIMEOUT = 10.0
DIFF_TIMEOUT = 60.0
DIFF_MISMATCH = "MISMATCH"
DIFF_OK = "ok"


@dataclass(frozen=True)
class CheckOptions:
    """What to run for each day."""

    examples_only: bool
    diff: bool
    timeout: float
    verbose: bool


@dataclass
class DayReport:
    """Collected one-line entries for a day and whether everything passed."""

    entries: list[str] = field(default_factory=list)
    passed: bool = True

    def add(self, entry: str | None, failed: bool = False) -> None:
        """Record an entry (None = nothing worth printing); a failure flips the day to FAIL."""
        if entry is not None:
            self.entries.append(entry)
        if failed:
            self.passed = False

    def line(self, day: int) -> str:
        """The token-cheap summary: `dayNN PASS | item | item`."""
        status = "PASS" if self.passed else "FAIL"
        return " | ".join([f"day{day:02d} {status}", *self.entries])


def _crash_entry(tag: str, outcome: RunResult, limit: float) -> str | None:
    """Entry for a run that produced no answer at all (killed or raised)."""
    if outcome.get("timeout"):
        return f"{tag} SLOW >{limit:g}s"
    error = outcome.get("err")
    if error is not None:
        return f"{tag} ERR {error}"
    return None


def _answer_entry(
    tag: str, outcome: RunResult, want: Answer, *, verbose: bool, is_input: bool
) -> tuple[str | None, bool]:
    """Compare an answer with the expectation: (entry or None, failed). Real-input passes are always shown."""
    answer = outcome.get("ans")
    seconds = outcome.get("seconds", 0)
    if answer is None:
        return (f"{tag} TODO" if verbose or want is not None else None), False
    if want is None:
        return f"{tag}={answer}? {seconds:.2f}s", False
    if str(want) != answer:
        return f"{tag} FAIL got {answer} want {want}", True
    return (f"{tag} ok {seconds:.2f}s" if verbose or is_input else None), False


def _has_content(path: Path) -> bool:
    return path.exists() and bool(path.read_text().strip())


def _check_file(day: int, filename: str, expected: dict[str, Answer], options: CheckOptions, report: DayReport) -> None:
    """Run both parts on one input file and record the outcomes.

    Example parts without an expected answer are skipped; examples are tiny, so they get at most
    EXAMPLE_HANG_TIMEOUT seconds before counting as a hang.
    """
    is_input = filename == INPUT_FILE
    label = "in" if is_input else filename.removesuffix(".txt").replace("example", "ex")
    limit = options.timeout if is_input else min(options.timeout, EXAMPLE_HANG_TIMEOUT)
    for part in PARTS:
        want = expected.get(f"p{part}")
        if want is None and not is_input:
            continue
        outcome = run_part(day, part, filename, limit)
        tag = f"{label}.p{part}"
        crash = _crash_entry(tag, outcome, limit)
        if crash is None:
            report.add(*_answer_entry(tag, outcome, want, verbose=options.verbose, is_input=is_input))
        else:
            report.add(crash, failed=True)


def _check_diff(day: int, report: DayReport) -> None:
    """Brute force vs fast solution on random small inputs (needs gen + bruteN)."""
    for part in PARTS:
        outcome = run_part(day, part, "-", DIFF_TIMEOUT, mode="diff")
        verdict = outcome.get("ans")
        error = outcome.get("err")
        if verdict == DIFF_MISMATCH:
            report.add(f"diff.p{part} {outcome.get('note')}", failed=True)
        elif verdict == DIFF_OK:
            report.add(f"diff.p{part} ok")
        elif error is not None:
            report.add(f"diff.p{part} ERR {error}", failed=True)


def check_day(day: int, options: CheckOptions) -> bool:
    """Check one day, print its summary line and return whether it passed."""
    folder = input_dir(day)
    if not (solution_dir(day) / "solve.py").exists():
        print(f"day{day:02d} missing")
        return False
    report = DayReport()
    for filename, expected in load_answers(day).items():
        if filename == INPUT_FILE and options.examples_only:
            continue
        if _has_content(folder / filename):
            _check_file(day, filename, expected, options, report)
    if options.diff:
        _check_diff(day, report)
    print(report.line(day))
    return report.passed


def _all_days() -> list[int]:
    return [int(folder.name.removeprefix("day")) for folder in sorted(DAYS.glob("day[0-9][0-9]"))]


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("days", nargs="*", type=int)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--examples", action="store_true")
    parser.add_argument("--diff", action="store_true")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    days = _all_days() if args.all and not args.days else args.days
    if not days:
        parser.error("give a day or --all")
    options = CheckOptions(examples_only=args.examples, diff=args.diff, timeout=args.timeout, verbose=args.verbose)
    outcomes = [check_day(day, options) for day in days]
    sys.exit(0 if all(outcomes) else 1)


if __name__ == "__main__":
    main()
