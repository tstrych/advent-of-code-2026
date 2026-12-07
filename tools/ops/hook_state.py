"""What the Claude Code hook (.claude/hooks/quality_hooks.py) remembers between events, and how it reads them.

HookState is the dirty days / repo files since the last clean Stop (settings().paths.hook_state), validated by
pydantic on every read. edited_paths gives the file(s) a PostToolUse event names (Edit, Write, MultiEdit:
`file_path`; NotebookEdit: `notebook_path`); EditedFile maps one to its day, to repo code or configuration
(settings().hook.repo_code_dirs and repo_files, inside this project), or to anything else.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field, TypeAdapter

from config.settings import project_root, repo_relative, settings

type HookEvent = dict[str, object]


def parsed_event(text: str) -> HookEvent:
    """The hook event JSON Claude Code writes to stdin, validated as an object."""
    return TypeAdapter(HookEvent).validate_json(text)


def edited_paths(event: HookEvent) -> tuple[str, ...]:
    """The path(s) the tool call edited, from settings().hook.edited_path_keys of its tool_input (none if absent)."""
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return ()
    named = (tool_input.get(key) for key in settings().hook.edited_path_keys)
    return tuple(path for path in named if isinstance(path, str) and path)


class HookState(BaseModel):
    """Days and repo files edited since the last clean Stop, and how often Stop was blocked for them."""

    dirty_days: list[int] = Field(default_factory=list)
    dirty_files: list[str] = Field(default_factory=list)
    blocks: int = 0

    @classmethod
    def path(cls) -> Path:
        """Where the hook remembers dirty days and files between events (settings().paths.hook_state)."""
        return project_root() / settings().paths.hook_state

    @classmethod
    def load(cls) -> HookState:
        """Read and validate the state file (fresh state if missing)."""
        if not cls.path().exists():
            return cls()
        return cls.model_validate_json(cls.path().read_text())

    def save(self) -> None:
        """Write the state file."""
        self.path().write_text(self.model_dump_json())

    def track(self, edit: DayEdit | RepoEdit) -> None:
        """Save this state plus an edited day / repo file, remembered until the next clean Stop."""
        match edit:
            case DayEdit(day=day):
                days = sorted({*self.dirty_days, day})
                self.model_copy(update={"dirty_days": days}).save()
            case RepoEdit(path=path):
                files = sorted({*self.dirty_files, repo_relative(project_root() / path)})
                self.model_copy(update={"dirty_files": files}).save()


@dataclass(frozen=True)
class DayEdit:
    """An edited file inside a days/dayNN/ folder: that day's checks run."""

    path: str
    day: int


@dataclass(frozen=True)
class RepoEdit:
    """An edited repo .py file or gate configuration (settings().hook.repo_code_dirs, repo_files): the gate runs."""

    path: str


@dataclass(frozen=True)
class OtherEdit:
    """Any other edited file: the hook ignores it."""

    path: str


type Edit = DayEdit | RepoEdit | OtherEdit


@dataclass(frozen=True)
class EditedFile:
    """A file a tool call touched, as given by Claude Code (absolute or repo-relative)."""

    path: str

    def classified(self) -> Edit:
        """A day file (with its day number), repo code or configuration, or anything else."""
        _, found, rest = self.path.partition(f"{settings().paths.days}/day")
        digits, separator = rest[:2], rest[2:3]
        if found and len(digits) == len("NN") and digits.isdecimal() and separator == "/":
            return DayEdit(self.path, int(digits))
        return RepoEdit(self.path) if self._is_repo_edit() else OtherEdit(self.path)

    def _is_repo_edit(self) -> bool:
        hook = settings().hook
        if not (project_root() / self.path).is_relative_to(project_root()):
            return False
        anchored = f"/{self.path}"
        in_code_dir = any(f"/{folder}/" in anchored for folder in hook.repo_code_dirs)
        is_repo_file = any(anchored.endswith(f"/{name}") for name in hook.repo_files)
        return (in_code_dir and self.path.endswith(".py")) or is_repo_file
