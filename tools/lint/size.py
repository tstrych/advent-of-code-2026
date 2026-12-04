"""Size limits that keep the structure navigable: short modules and small packages.

Long modules are found by pylint's too-many-lines check; packages with too many modules by counting
them. Both signal that a split is due: a module that grew past the limit mixes responsibilities, and a
package with too many modules hides its structure. The limits live in settings().lint.
"""

from __future__ import annotations

import subprocess

from config.settings import project_root, settings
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
    completed = subprocess.run(command, cwd=project_root(), capture_output=True, text=True, check=False)
    return [line for line in completed.stdout.splitlines() if "C0302" in line]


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


def package_size_issues() -> list[str]:
    """Packages holding more modules than the limit: time to split into subpackages."""
    limit = settings().lint.max_modules_per_package
    oversized = sorted((package, _module_count(package)) for package in _packages())
    return [
        f"{package}: {count} modules > {limit}, split it into subpackages"
        for package, count in oversized
        if count > limit
    ]
