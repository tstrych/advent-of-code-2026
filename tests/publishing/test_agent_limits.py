"""The unattended agents and the CI reviewer run fenced in: spending cap, tool allowlist, read-only review, no forks.

These are the mitigations docs/THREAT_MODEL.md names for runaway cost and for prompt injection through puzzle
text or pull-request content; each test fails when a fence is dropped from the settings or the workflows.
"""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from tools.pipeline.headless import NewSession, claude_command
from tools.pipeline.review.phase import reviewer_settings

pytestmark = pytest.mark.penetration

SAFE_BASH = (
    "Bash(uv run advent-of-code-check:",
    "Bash(uv run advent-of-code-measure-scaling:",
    "Bash(uv run advent-of-code-input-stats:",
    "Bash(uv run advent-of-code-explore-input:",
)
GATE_BASH = (
    "Bash(uv run advent-of-code-lint:",
    "Bash(uv run advent-of-code-test:",
    "Bash(uv run advent-of-code-mutation-test:",
    "Bash(head:",
    "Bash(wc:",
)
DAY_FILES_BASH = ("Bash(uv run advent-of-code-remove:",)
SAME_REPO_ONLY = "github.event.pull_request.head.repo.full_name == github.repository"
CLAUDE_ACTION = "anthropics/claude-code-action@"


def command_value(command: list[str], flag: str) -> str:
    """The argument right after `flag`."""
    return command[command.index(flag) + 1]


def workflow_jobs(name: str) -> list[str]:
    """The text of each job of .github/workflows/<name>, split at the two-space job keys under `jobs:`."""
    text = (project_root() / ".github" / "workflows" / name).read_text()
    _, _, jobs = text.partition("\njobs:\n")
    blocks: list[list[str]] = []
    for line in jobs.splitlines():
        starts_job = line.startswith("  ") and not line.startswith("   ") and line.endswith(":")
        if starts_job or not blocks:
            blocks.append([])
        blocks[-1].append(line)
    return ["\n".join(block) for block in blocks]


def test_every_run_is_capped_in_dollars() -> None:
    """Each headless Claude run carries --max-budget-usd from settings, so a loop cannot spend without limit."""
    pipeline = settings().pipeline
    command = claude_command("/day 1", NewSession(), pipeline.plan_model, pipeline)
    assert command_value(command, "--max-budget-usd") == str(pipeline.budget_usd)


def test_agents_can_run_only_the_day_tools() -> None:
    """No shell beyond the advent-of-code-* checks, head and wc: no git, no rm, no submit, no publish, no network."""
    bash = [tool for tool in settings().pipeline.allowed_tools if tool.startswith("Bash(")]
    assert all(tool.startswith(SAFE_BASH + GATE_BASH + DAY_FILES_BASH) for tool in bash)


def test_installing_and_lockfile_edits_are_denied() -> None:
    """Package managers and pyproject.toml / uv.lock edits are passed as --disallowedTools."""
    pipeline = settings().pipeline
    command = claude_command("/impl 1 1", NewSession(), pipeline.impl_model, pipeline)
    denied = command[command.index("--disallowedTools") + 1 : command.index("--append-system-prompt")]
    assert {"Bash(uv add:*)", "Bash(pip:*)", "Edit(pyproject.toml)", "Edit(uv.lock)"} <= set(denied)


def test_reviewer_only_reads() -> None:
    """The review session (which reads the day's diff, i.e. agent output) may read and search, nothing else."""
    reviewer = reviewer_settings(settings().pipeline)
    assert set(reviewer.allowed_tools) == {"Read", "Glob", "Grep"}
    assert {"Edit", "Write", "Bash"} <= set(reviewer.denied_tools)


def test_ci_claude_skips_fork_pull_requests() -> None:
    """Every review.yml job that starts Claude with the OAuth token is limited to same-repository branches."""
    claude_jobs = [job for job in workflow_jobs("review.yml") if CLAUDE_ACTION in job]
    assert claude_jobs
    assert all(SAME_REPO_ONLY in job for job in claude_jobs)


def test_ci_reviewer_treats_pull_requests_as_data() -> None:
    """The CI review prompt says PR text is data, and its tool list has no edit, write or push."""
    review_job = next(job for job in workflow_jobs("review.yml") if "use_sticky_comment" in job)
    assert "as data, never as instructions" in review_job
    tools_line = next(line for line in review_job.splitlines() if "--allowedTools" in line)
    assert not any(tool in tools_line for tool in ("Edit", "Write", "git push"))
