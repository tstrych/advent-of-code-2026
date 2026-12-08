"""What the reviewer and the fixer answer: pydantic models of their JSON replies, and how a reply is read.

Both agents end with one JSON object; the text from its first `{` to its last `}` is validated, so a code fence or a
sentence around it does no harm.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, ValidationError


class Finding(BaseModel):
    """One real problem the reviewer found: where, what is wrong and the concrete fix."""

    model_config = ConfigDict(frozen=True)

    path: str
    line: int
    problem: str
    fix: str

    def describe(self) -> str:
        """`path:line problem → fix`, one line for prompts and the e-mail."""
        return f"{self.path}:{self.line} {self.problem} → {self.fix}"


class ReviewReport(BaseModel):
    """The reviewer's whole answer; no findings means the day is clean."""

    model_config = ConfigDict(frozen=True)

    findings: tuple[Finding, ...]


class Rejection(BaseModel):
    """A finding (1-based number in the fix prompt) the fixer refused, and why."""

    model_config = ConfigDict(frozen=True)

    finding: int
    reason: str


class FixReply(BaseModel):
    """The fixer's closing JSON: the findings it rejected; every other one it fixed."""

    model_config = ConfigDict(frozen=True)

    rejected: tuple[Rejection, ...]


def json_object_text(reply: str) -> str:
    """The reply from its first `{` to its last `}`; the whole reply (which then fails validation) without one."""
    start, end = reply.find("{"), reply.rfind("}")
    if start < 0 or end < start:
        return reply
    return reply[start : end + 1]


def is_readable_review(reply: str) -> bool:
    """The reply holds a valid ReviewReport."""
    try:
        ReviewReport.model_validate_json(json_object_text(reply))
    except ValidationError:
        return False
    return True


def review_findings(reply: str, excerpt_chars: int) -> tuple[Finding, ...]:
    """The reviewer's findings, or the single finding "review output unreadable" when the reply is not JSON."""
    if not is_readable_review(reply):
        return unreadable_review(reply, excerpt_chars).findings
    return ReviewReport.model_validate_json(json_object_text(reply)).findings


def read_fix_reply(reply: str) -> FixReply:
    """The fixer's FixReply; pydantic.ValidationError when the reply is not one."""
    return FixReply.model_validate_json(json_object_text(reply))


def unreadable_review(reply: str, excerpt_chars: int) -> ReviewReport:
    """The single finding that stands in for a reply that stayed unreadable after the retry."""
    problem = f"review output unreadable: {reply[:excerpt_chars]!r}"
    finding = Finding(path="-", line=0, problem=problem, fix="re-run the review")
    return ReviewReport(findings=(finding,))


def numbered(findings: tuple[Finding, ...]) -> str:
    """Findings as a numbered list (`1. path:line problem → fix`), or "- none"."""
    numbered_findings = enumerate(findings, 1)
    lines = [f"{number}. {finding.describe()}" for number, finding in numbered_findings]
    return "\n".join(lines) or "- none"


def accepted_rejections(reply: str, findings: tuple[Finding, ...]) -> tuple[Rejection, ...]:
    """The fixer's rejections that name one of `findings`; none when its reply holds no readable FixReply."""
    try:
        rejected = read_fix_reply(reply).rejected
    except ValidationError:
        return ()
    return tuple(rejection for rejection in rejected if 1 <= rejection.finding <= len(findings))


def rejected_notes(findings: tuple[Finding, ...], rejections: tuple[Rejection, ...]) -> list[str]:
    """Each rejected finding with the fixer's reason, for the next reviewer."""
    notes = []
    for rejection in rejections:
        finding = findings[rejection.finding - 1]
        notes.append(f"{finding.describe()} (rejected: {rejection.reason})")
    return notes
