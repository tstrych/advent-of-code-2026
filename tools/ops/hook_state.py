"""What the Claude Code hook (.claude/hooks/aoc_hook.py) remembers between events, and how it reads them.

HookState is the dirty days / repo files since the last clean Stop (settings().paths.hook_state); EditedFile is
the file a PostToolUse event names, mapped to its day or to repo code.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from config.settings import project_root, settings


@dataclass
class HookState:
    """Days edited since the last clean Stop, and how often Stop was blocked for them."""

    dirty_days: list[int] = field(default_factory=list)
    dirty_files: list[str] = field(default_factory=list)
    blocks: int = 0

    @classmethod
    def path(cls) -> Path:
        """Where the hook remembers dirty days and files between events (settings().paths.hook_state)."""
        return project_root() / settings().paths.hook_state

    @classmethod
    def load(cls) -> HookState:
        """Read the state file (fresh state if missing)."""
        if not cls.path().exists():
            return cls()
        stored = json.loads(cls.path().read_text())
        dirty_days = [int(day) for day in stored["dirty_days"]]
        dirty_files = [str(path) for path in stored["dirty_files"]]
        return cls(dirty_days=dirty_days, dirty_files=dirty_files, blocks=int(stored["blocks"]))

    def save(self) -> None:
        """Write the state file."""
        snapshot = {"dirty_days": self.dirty_days, "dirty_files": self.dirty_files, "blocks": self.blocks}
        self.path().write_text(json.dumps(snapshot))

    def track(self, edited: EditedFile) -> None:
        """Remember an edited day / repo file until the next clean Stop, and save."""
        days = edited.day_numbers()
        if days:
            self.dirty_days = sorted({*self.dirty_days, *days})
        else:
            root = project_root()
            self.dirty_files = sorted({*self.dirty_files, edited.path.removeprefix(f"{root}/")})
        self.save()


@dataclass(frozen=True)
class EditedFile:
    """The file an Edit/Write tool call touched, as given by Claude Code (absolute or repo-relative)."""

    path: str

    @classmethod
    def of(cls, event: dict[str, object]) -> EditedFile:
        """The file_path of the tool call ("" if none)."""
        tool_input = event.get("tool_input")
        return cls(str(tool_input.get("file_path", "")) if isinstance(tool_input, dict) else "")

    def day_numbers(self) -> list[int]:
        """[NN] for a file inside a days/dayNN/ folder, [] otherwise."""
        days_folder = settings().paths.days
        _, found, rest = self.path.partition(f"{days_folder}/day")
        digits, separator = rest[:2], rest[2:3]
        is_day = len(digits) == len("NN") and digits.isdecimal() and separator == "/"
        return [int(digits)] if found and is_day else []

    def is_repo_code(self) -> bool:
        """A .py file under one of settings().hook.repo_code_dirs."""
        anchored = f"/{self.path}"
        in_code_dir = any(f"/{folder}/" in anchored for folder in settings().hook.repo_code_dirs)
        return in_code_dir and self.path.endswith(".py")
