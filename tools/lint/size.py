"""Size limits that keep the structure navigable: short modules and small packages.

Long modules are found by pylint's too-many-lines check; packages with too many modules by counting
them. Both signal that a split is due: a module that grew past the limit mixes responsibilities, and a
package with too many modules hides its structure.
"""

from __future__ import annotations

import subprocess
import sys

from tools.common import ROOT

MAX_MODULE_LINES = 200
MAX_MODULES_PER_PACKAGE = 8
PACKAGE_ROOTS = ("lib", "tools", "tests", "days")
IGNORED_PARTS = frozenset(("__pycache__", ".venv", "template", "input", "output"))


def file_length_issues(paths: list[str]) -> list[str]:
    """Modules longer than MAX_MODULE_LINES lines (pylint C0302)."""
    command = [
        sys.executable,
        "-m",
        "pylint",
        "--disable=all",
        "--enable=too-many-lines",
        f"--max-module-lines={MAX_MODULE_LINES}",
        "--score=n",
        *paths,
    ]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return [line for line in completed.stdout.splitlines() if "C0302" in line]


def _module_count(package: str) -> int:
    modules = (ROOT / package).glob("*.py")
    return sum(1 for module in modules if module.name != "__init__.py")


def package_size_issues() -> list[str]:
    """Packages holding more than MAX_MODULES_PER_PACKAGE modules: time to split into subpackages."""
    packages = {
        str(init.parent.relative_to(ROOT))
        for root in PACKAGE_ROOTS
        for init in (ROOT / root).rglob("__init__.py")
        if IGNORED_PARTS.isdisjoint(init.relative_to(ROOT).parts)
    }
    oversized = sorted((package, _module_count(package)) for package in packages)
    return [
        f"{package}: {count} modules > {MAX_MODULES_PER_PACKAGE}, split it into subpackages"
        for package, count in oversized
        if count > MAX_MODULES_PER_PACKAGE
    ]
