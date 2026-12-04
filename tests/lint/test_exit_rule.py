"""EXIT001: the process stops only through tools.runtime (fail / exit_with)."""

from __future__ import annotations

import textwrap

import pytest

from tools.lint.rules import exits

pytestmark = pytest.mark.unit

EXITS_SOURCE = textwrap.dedent(
    """
    import argparse
    import os


    def main() -> None:
        parser = argparse.ArgumentParser()
        if parser.parse_args().quiet:
            parser.exit(1)
        raise SystemExit(2)


    def cleanup() -> None:
        try:
            run()
        except SystemExit:
            os._exit(3)
        exit(4)


    def allowed() -> None:
        parser.error("bad usage")
        fail("broken")
        exit_with(1)
    """,
)


def test_finds_every_way_out() -> None:
    """parser.exit, SystemExit (raised or caught), os._exit and the exit builtin; not fail/exit_with/error."""
    found = exits.exit_findings(EXITS_SOURCE)
    assert [(line, call) for line, call in found] == [
        (9, "parser.exit"),
        (10, "SystemExit"),
        (16, "SystemExit"),
        (17, "os._exit"),
        (18, "exit"),
    ]


def test_runtime_is_the_home() -> None:
    """tools/runtime.py may call sys.exit; the stage reports nothing there and nothing in the repo today."""
    assert not exits.exit_issues(["tools"])


def test_issue_line_format() -> None:
    """The issue names the code, what was used and the two allowed ways out."""
    issue = exits.exit_issue("tools/x.py", 9, "parser.exit")
    assert issue == "tools/x.py:9 EXIT001 parser.exit: stop through tools.runtime.fail(message) or exit_with(status)"
