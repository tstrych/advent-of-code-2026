"""One implementer round's verification and what the round ended in.

`verify` runs `advent-of-code-check` with the pre-submit flags (examples, bruteN vs the fast part) and the part on the
real input; `round_outcome` turns the implementer's reply and both results into a package request, a problem for the
planner or a verified answer.
"""

from __future__ import annotations

from config.sections.automation import PipelineSettings
from config.settings import settings
from lib.records import Record
from tools.answers import Part
from tools.commands import check_command
from tools.pipeline import ledger
from tools.pipeline.headless import ClaudeRun
from tools.pipeline.solving.packages import NoMissingModuleError, requested_package
from tools.process import Completed, run_in_root
from tools.runner.launch import run_part
from tools.runner.wire import Answered, RunOutcome


class RoundCheck(Record):
    """What `advent-of-code-check` printed and whether it passed, and the real-input run."""

    check: Completed
    real_run: RunOutcome

    def runtime_or(self, earlier: ledger.Runtime) -> ledger.Runtime:
        """The real-input run's seconds when it answered, else `earlier`."""
        if isinstance(self.real_run, Answered):
            return ledger.Seconds(elapsed=self.real_run.seconds)
        return earlier


def verify(day: int, part: Part, pipeline: PipelineSettings) -> RoundCheck:
    """The pre-submit check of the day and the part's run on the real input."""
    check = run_in_root(check_command([day], *pipeline.pre_submit_check_flags))
    real_run = run_part(day, part, settings().paths.input_file, settings().limits.part_timeout_s)
    return RoundCheck(check=check, real_run=real_run)


def _implementation_outcome(reply: ClaudeRun, check: Completed, real_run: RunOutcome) -> ledger.RoundOutcome:
    """The real-input answer when the check passes and the part answered, else why the round failed."""
    excerpt_chars = settings().pipeline.excerpt_chars
    if reply.gave_up:
        return ledger.Problem(reason=f"The implementer gave up: {reply.reply[:excerpt_chars]}")
    match real_run:
        case Answered(answer=answer) if check.succeeded and answer:
            return ledger.Verified(answer=answer)
        case _:
            return ledger.Problem(
                reason=f"After implementation the check fails: {check.stdout.strip()[:excerpt_chars]}"
            )


def round_outcome(reply: ClaudeRun, check: Completed, real_run: RunOutcome, marker: str) -> ledger.RoundOutcome:
    """A package request first (the round cannot succeed without it), else the implementation's outcome."""
    try:
        return ledger.PackageNeeded(request=requested_package(reply.reply, check.stdout, marker))
    except NoMissingModuleError:
        return _implementation_outcome(reply, check, real_run)
