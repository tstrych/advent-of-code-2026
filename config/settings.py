"""The root Settings object, read once from the environment and .env, then frozen."""

from __future__ import annotations

import functools
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from config.sections.automation import MailSettings, PipelineSettings, ScheduleSettings
from config.sections.formats import FormatSettings
from config.sections.publishing import AgentLogSettings, GuardSettings, PublishingSettings
from config.sections.quality import HookSettings, LintSettings, TestingSettings
from config.sections.readme import ReadmeSettings
from config.sections.solving import (
    ClockSettings,
    LimitSettings,
    ParallelSettings,
    PathSettings,
    VerifySettings,
    WebsiteSettings,
)


def project_root() -> Path:
    """The repository root: the folder holding config/."""
    return Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """All sections; override any field with ADVENT_OF_CODE_<SECTION>__<FIELD>=value in the environment or .env."""

    model_config = SettingsConfigDict(
        env_prefix="ADVENT_OF_CODE_",
        env_nested_delimiter="__",
        env_file=project_root() / ".env",
        extra="forbid",
        frozen=True,
    )

    paths: PathSettings = PathSettings()
    website: WebsiteSettings = WebsiteSettings()
    clock: ClockSettings = ClockSettings()
    limits: LimitSettings = LimitSettings()
    verify: VerifySettings = VerifySettings()
    parallel: ParallelSettings = ParallelSettings()
    pipeline: PipelineSettings = PipelineSettings()
    mail: MailSettings = MailSettings()
    schedule: ScheduleSettings = ScheduleSettings()
    publishing: PublishingSettings = PublishingSettings()
    guard: GuardSettings = GuardSettings()
    agent_log: AgentLogSettings = AgentLogSettings()
    lint: LintSettings = LintSettings()
    hook: HookSettings = HookSettings()
    testing: TestingSettings = TestingSettings()
    formats: FormatSettings = FormatSettings()
    readme: ReadmeSettings = ReadmeSettings()


@functools.cache
def settings() -> Settings:
    """The validated settings (read once per process; tests call settings.cache_clear())."""
    return Settings()


def repo_relative(path: Path) -> str:
    """A path inside the project as seen from its root, with forward slashes (ValueError for one outside)."""
    return path.relative_to(project_root()).as_posix()


@functools.cache
def prompt(name: str) -> str:
    """The text of config/prompts/<name>.md, stripped."""
    return (project_root() / "config" / "prompts" / f"{name}.md").read_text().strip()
