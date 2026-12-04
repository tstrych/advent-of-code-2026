"""Run inside an isolated project copy (tests/isolation.py): one lint stage, or what the reviewer sees of a day.

usage: python -P -m tests.isolation_probe OUTPUT path-stage LABEL PATH ...
       python -P -m tests.isolation_probe OUTPUT repo-stage LABEL
       python -P -m tests.isolation_probe OUTPUT day-changes DAY
Writes the stage's issue lines, or the day's changes, to the file OUTPUT, as the function returns them.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools.lint.quality import path_stages, repo_stages
from tools.pipeline.review.gate import day_changes


def probe_parser() -> argparse.ArgumentParser:
    """One subcommand per probe."""
    parser = argparse.ArgumentParser(prog="isolation_probe")
    parser.add_argument("output", type=Path)
    probes = parser.add_subparsers(dest="probe", required=True)
    path_stage = probes.add_parser("path-stage")
    path_stage.add_argument("label")
    path_stage.add_argument("paths", nargs="+")
    repo_stage = probes.add_parser("repo-stage")
    repo_stage.add_argument("label")
    changes = probes.add_parser("day-changes")
    changes.add_argument("day", type=int)
    return parser


def probe_text(arguments: argparse.Namespace) -> str:
    """What the chosen probe returns, as text."""
    match arguments.probe:
        case "path-stage":
            return "\n".join(path_stages()[arguments.label](arguments.paths))
        case "repo-stage":
            return "\n".join(repo_stages()[arguments.label]())
        case _:
            return day_changes(arguments.day)


def main() -> None:
    """Write what the chosen probe returns to the output file."""
    arguments = probe_parser().parse_args()
    arguments.output.write_text(probe_text(arguments))


if __name__ == "__main__":
    main()
