"""The runner's typed wire: run and diff outcomes are separate types, a TODO part is not timed as 0s."""

from __future__ import annotations

import json

import pytest

from tools.runner import wire
from tools.verify.scale import NoFitError, Probe, measure

CASES = 200
BUDGET_S = 1.0
SIZES = (10, 20)


def line(fields: dict[str, object]) -> str:
    """One runner line, as tools/verify/run.py prints it."""
    return json.dumps(fields)


@pytest.mark.unit
def test_run_line_reads_as_answered() -> None:
    """An answer with its seconds is Answered; todo is Todo."""
    answer_line = line({"ans": "42", "seconds": 0.5})
    assert wire.read_line(answer_line, wire.answered) == wire.Answered(answer="42", seconds=0.5)
    assert wire.read_line(line({"todo": True}), wire.answered) == wire.Todo()


@pytest.mark.unit
def test_diff_lines_read_as_diff_outcomes() -> None:
    """Agreed carries the case count, mismatch its note; an answer line is not a diff outcome."""
    agreed = line({"diff": wire.DiffVerdict.AGREED, "cases": CASES, "seconds": 0.1})
    mismatch = line({"diff": wire.DiffVerdict.MISMATCH, "note": "case 3"})
    assert wire.read_line(agreed, wire.compared) == wire.DiffAgreed(cases=CASES)
    assert wire.read_line(mismatch, wire.compared) == wire.DiffMismatch(note="case 3")
    answer_line = line({"ans": "ok", "seconds": 0})
    assert isinstance(wire.read_line(answer_line, wire.compared), wire.Crashed)


@pytest.mark.unit
def test_modes_are_the_cli_choices() -> None:
    """--mode accepts exactly run and diff."""
    assert [str(mode) for mode in wire.Mode] == ["run", "diff"]


@pytest.mark.unit
def test_todo_part_is_reported_not_timed() -> None:
    """A part that raises NotImplementedError stops advent-of-code-measure-scaling with TODO instead of a 0s timing."""
    probe = Probe(label="n", budget=BUDGET_S, run_at=lambda _size: wire.Todo())
    with pytest.raises(NoFitError, match="TODO"):
        measure(probe, list(SIZES))
