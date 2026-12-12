"""GitHub workflow files as the README sees them: each file's triggers, jobs and numeric env values.

Read line by line (the files are plain, two-space indented YAML), so no YAML library is needed.
"""

from __future__ import annotations

from config.settings import project_root, settings
from lib.records import Record


class WorkflowSummary(Record):
    """A GitHub workflow's triggers (a schedule with its cron) and jobs, in file order."""

    triggers: tuple[str, ...]
    jobs: tuple[str, ...]


def workflow_files() -> dict[str, str]:
    """Each workflow file's name and text."""
    folder = project_root() / settings().readme.workflows_folder
    return {path.name: path.read_text() for path in sorted(folder.glob("*.yml"))}


def block_lines(text: str, block: str) -> list[str]:
    """The indented lines under the top-level `block:` key."""
    lines: list[str] = []
    inside = False
    for line in text.splitlines():
        if line and not line.startswith(" "):
            inside = line.strip() == f"{block}:"
        elif inside:
            lines.append(line)
    return lines


def unquoted(text: str) -> str:
    """The text without surrounding whitespace and double quotes."""
    return text.strip().strip(settings().readme.yaml_quote)


def is_direct_key(line: str) -> bool:
    """A `key:` line exactly one indent level deep."""
    depth = len(line) - len(line.lstrip())
    return depth == settings().readme.workflow_indent and line.rstrip().endswith(":")


def top_level_keys(text: str, block: str) -> list[str]:
    """The keys directly under a top-level `block:`, each `- cron:` turning its key into `schedule <cron>`."""
    keys: list[str] = []
    for line in block_lines(text, block):
        stripped = line.strip()
        if is_direct_key(line):
            keys.append(stripped.removesuffix(":"))
        elif stripped.startswith(settings().readme.cron_prefix) and keys:
            keys[-1] = f"schedule {unquoted(stripped.removeprefix(settings().readme.cron_prefix))}"
    return keys


def workflow_summary(text: str) -> WorkflowSummary:
    """The workflow's triggers (`on:`) and jobs (`jobs:`)."""
    return WorkflowSummary(
        triggers=tuple(top_level_keys(text, "on")),
        jobs=tuple(top_level_keys(text, "jobs")),
    )


def env_number(text: str, name: str) -> int:
    """The integer value of the `name:` env line in a workflow; LookupError when it has none."""
    for line in text.splitlines():
        key, _, number = line.strip().partition(": ")
        if key == name:
            return int(unquoted(number))
    raise LookupError(f"no {name}: line in the workflow")


def ci_fix_rounds() -> int:
    """How many review-fix commits the CI fixer may push to one day PR (its workflow's env limit)."""
    readme = settings().readme
    return env_number(workflow_files()[readme.review_workflow], readme.ci_fix_rounds_env)
