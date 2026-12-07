"""Size limits that keep the structure navigable: short modules and small packages.

Long modules are found by pylint's too-many-lines check; packages with too many modules by counting
them. Both signal that a split is due: a module that grew past the limit mixes responsibilities, and a
package with too many modules hides its structure. The limits live in settings().lint.
"""

from __future__ import annotations

from pathlib import Path

from config.settings import project_root, settings
from tools.process import run_in_root
from tools.runtime import python_executable


def file_length_issues(paths: list[str]) -> list[str]:
    """Modules longer than the module line limit (pylint C0302)."""
    command = [
        python_executable(),
        "-m",
        "pylint",
        "--disable=all",
        "--enable=too-many-lines",
        f"--max-module-lines={settings().lint.max_module_lines}",
        "--score=n",
        *paths,
    ]
    return [line for line in run_in_root(command).stdout.splitlines() if "C0302" in line]


def _module_count(package: str) -> int:
    modules = (project_root() / package).glob("*.py")
    return sum(1 for module in modules if module.name != "__init__.py")


def _packages() -> set[str]:
    root = project_root()
    lint = settings().lint
    ignored = set(lint.package_ignored_parts)
    return {
        str(init.parent.relative_to(root))
        for package_root in lint.package_roots
        for init in (root / package_root).rglob("__init__.py")
        if ignored.isdisjoint(init.relative_to(root).parts)
    }


def _touches(package: Path, linted: Path) -> bool:
    """The linted path is the package, lies inside it, or contains it."""
    return package == linted or package in linted.parents or linted in package.parents


def _linted(package: Path, linted: list[Path]) -> bool:
    return any(_touches(package, path) for path in linted)


def package_size_issues(paths: list[str]) -> list[str]:
    """Packages the linted paths are in or contain, holding more modules than the limit: time to split them.

    A path run (`advent-of-code-lint days/day05/solution`) checks the same limit as the whole-repository run, so an
    agent linting its own folder sees what the gate will reject.
    """
    root = project_root()
    linted = [(root / path).resolve() for path in paths]
    limit = settings().lint.max_modules_per_package
    touched = (package for package in _packages() if _linted(root / package, linted))
    oversized = sorted((package, _module_count(package)) for package in touched)
    return [
        f"{package}: {count} modules > {limit}, split it into subpackages"
        for package, count in oversized
        if count > limit
    ]
