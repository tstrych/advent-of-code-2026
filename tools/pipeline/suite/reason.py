"""Why a pipeline phase (the test phase, the review loop) was skipped or ended as it did.

`Because(text)` when there is something to say (a skip, an agent that gave up), `Unexplained()` when the phase's
status says it all. `texts` is what the report and the journal show: one line, or none.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Because:
    """A phase's reason, in one line."""

    text: str

    @property
    def texts(self) -> tuple[str, ...]:
        """The one line to show."""
        return (self.text,)


@dataclass(frozen=True)
class Unexplained:
    """A phase whose status says it all: no reason to show."""

    @property
    def texts(self) -> tuple[str, ...]:
        """Nothing to show."""
        return ()


type PhaseReason = Because | Unexplained


def not_run_line(phase: str, reason: PhaseReason) -> str:
    """The report's heading for a phase that did not run: "Tests: not run (dry run)"."""
    return " ".join((f"{phase}: not run", *(f"({text})" for text in reason.texts)))
