"""Size limits: modules past the line limit (pylint) and packages past the module limit."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from config.settings import project_root, repo_relative, settings
from tools.lint import size

MODULE_LINES = 210
MODULE_LIMIT = 2
OVER_LIMIT = MODULE_LIMIT + 1


@pytest.fixture
def reread_lint_settings() -> Iterator[None]:
    """Settings re-read from the environment set by the test, and again after it."""
    settings.cache_clear()
    yield
    settings.cache_clear()


def package(folder: Path, module_count: int) -> Path:
    """A package in `folder` with an __init__.py and this many modules."""
    folder.mkdir(parents=True)
    (folder / "__init__.py").write_text('"""Package."""\n')
    for number in range(module_count):
        (folder / f"module_{number}.py").write_text('"""Module."""\n')
    return folder


@pytest.mark.functional
def test_long_module_is_reported(project_scratch: Path) -> None:
    """Pylint flags a module over settings().lint.max_module_lines; a short one passes."""
    long_module = project_scratch / "long_module.py"
    numbered = "\n".join(f"VALUE_{number} = {number}" for number in range(MODULE_LINES))
    long_module.write_text(f'"""Long."""\n\n{numbered}\n')
    short_module = project_scratch / "short_module.py"
    short_module.write_text('"""Short."""\n')
    issues = size.file_length_issues([str(long_module), str(short_module)])
    assert len(issues) == 1
    assert "long_module.py" in issues[0]
    assert "C0302" in issues[0]


@pytest.mark.component
@pytest.mark.usefixtures("reread_lint_settings")
def test_oversized_package_is_reported(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A package with more modules than the limit is named with its count; ignored folders and __init__ don't count."""
    big = package(project_scratch / "big", OVER_LIMIT)
    package(project_scratch / "small", MODULE_LIMIT)
    package(big / "__pycache__", OVER_LIMIT)
    monkeypatch.setenv("ADVENT_OF_CODE_LINT__PACKAGE_ROOTS", f'["{repo_relative(project_scratch)}"]')
    monkeypatch.setenv("ADVENT_OF_CODE_LINT__MAX_MODULES_PER_PACKAGE", str(MODULE_LIMIT))
    settings.cache_clear()
    big_name = str(big.relative_to(project_root()))
    assert size.package_size_issues([repo_relative(project_scratch)]) == [
        f"{big_name}: {OVER_LIMIT} modules > {MODULE_LIMIT}, split it into subpackages",
    ]


@pytest.mark.component
@pytest.mark.usefixtures("reread_lint_settings")
def test_path_run_checks_only_its_packages(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Linting a package, or a module in it, reports its size; linting a sibling package does not."""
    big = package(project_scratch / "big", OVER_LIMIT)
    small = package(project_scratch / "small", MODULE_LIMIT)
    monkeypatch.setenv("ADVENT_OF_CODE_LINT__PACKAGE_ROOTS", f'["{repo_relative(project_scratch)}"]')
    monkeypatch.setenv("ADVENT_OF_CODE_LINT__MAX_MODULES_PER_PACKAGE", str(MODULE_LIMIT))
    settings.cache_clear()
    assert len(size.package_size_issues([repo_relative(big)])) == 1
    assert len(size.package_size_issues([repo_relative(big / "module_0.py")])) == 1
    assert not size.package_size_issues([repo_relative(small)])
