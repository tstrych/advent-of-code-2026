"""One minimal violation per advent-of-code-lint stage: the modules planted in a toy day and the code the stage reports.

The toy day lives in an isolated project copy (tests/isolation.py).

A canary proves that its stage still fires. When a tool is upgraded, misconfigured or silently skipped, the
stage keeps printing nothing on the clean repo, which looks exactly like success; only a planted violation tells
the two apart. Every registered stage label needs an entry here (tests/lint/test_gate_canaries.py checks that).
"""

from __future__ import annotations

from collections.abc import Mapping

from config.settings import settings
from lib.records import Record

LONG_MODULE_LINES = 210
WIDE_PACKAGE_MODULES = 9
MISSPELLED = "receive".replace("ei", "ie")


class Canary(Record):
    """Modules (name -> source) for days/dayNN/solution/ and the text every reported issue line must contain."""

    modules: Mapping[str, str]
    expected: str


def _cloned_function(name: str) -> str:
    return f'''
def {name}(numbers: list[int]) -> int:
    """Sum of the even squares above a threshold, counted the long way."""
    total = 0
    for number in numbers:
        square = number * number
        if square % 2 == 0 and square > 10:
            total += square
        elif square > 100:
            total -= number
        else:
            total += 1
    return total
'''


def _long_module() -> str:
    assignments = "".join(f"step_{index} = {index}\n" for index in range(LONG_MODULE_LINES))
    return f'"""Far too long."""\n\n{assignments}'


def _wide_package() -> dict[str, str]:
    return {f"part_{index}": f'"""Module {index} of a package too wide."""\n' for index in range(WIDE_PACKAGE_MODULES)}


def retired_word() -> str:
    """The first retired abbreviation, spelled as the settings spell it."""
    return next(iter(settings().lint.retired_names))


def path_canaries() -> Mapping[str, Canary]:
    """Label -> canary for every path stage."""
    return {
        "ruff": Canary(modules={"unused": '"""Unused import."""\n\nimport os\n'}, expected="F401"),
        "mypy": Canary(
            modules={
                "mistyped": '"""Wrong return type."""\n\n\ndef doubled(number: int) -> str:\n    return number * 2\n'
            },
            expected="return-value",
        ),
        "wps ": Canary(
            modules={
                "vague": '"""Vague name."""\n\n\ndef doubled(data: int) -> int:\n'
                '    """Twice."""\n    return data * 2\n'
            },
            expected="WPS110",
        ),
        "cmt ": Canary(modules={"commented": '"""A comment."""\n\nanswer = 42  # the answer\n'}, expected="CMT"),
        "const": Canary(modules={"constant": '"""A module constant."""\n\nLIMIT = 3\n'}, expected="CONST001"),
        "none": Canary(
            modules={
                "optional": '"""An optional."""\n\n\ndef shown(count: int | None) -> str:\n    return str(count)\n'
            },
            expected="NONE001",
        ),
        "exit": Canary(
            modules={"leaving": '"""Own exit."""\n\n\ndef leave() -> None:\n    raise SystemExit(1)\n'},
            expected="EXIT001",
        ),
        "falsy": Canary(
            modules={
                "greeting": (
                    '"""Empty string as "not given"."""\n\n\n'
                    'def greet(name: str = "") -> str:\n    return name if name else "stranger"\n'
                ),
            },
            expected="FALSY001",
        ),
        "name": Canary(modules={"utils": '"""A grab bag."""\n'}, expected="NAME001"),
        "home": Canary(modules={"test_misplaced": '"""A test inside solution/."""\n'}, expected="TESTHOME001"),
        "dead": Canary(
            modules={"unreachable": '"""Unreachable."""\n\n\ndef stop() -> int:\n    return 1\n    print("never")\n'},
            expected="unreachable",
        ),
        "dup ": Canary(
            modules={"copied": f'"""Copy-paste."""\n{_cloned_function("first")}\n{_cloned_function("second")}'},
            expected="clone",
        ),
        "typo": Canary(
            modules={"spelling": f'"""Typo."""\n\n\ndef {MISSPELLED}() -> int:\n    return 1\n'}, expected=MISSPELLED
        ),
        "long": Canary(modules={"lengthy": _long_module()}, expected="C0302"),
        "pkg ": Canary(modules=_wide_package(), expected="subpackages"),
    }


def repo_canaries() -> Mapping[str, Canary]:
    """Label -> canary for every whole-repository stage."""
    return {
        "arch": Canary(
            modules={"layered": '"""Crosses a layer."""\n\nimport tools.runtime\n\nprint(tools.runtime)\n'},
            expected="tools.runtime",
        ),
        "same": Canary(
            modules={
                "first_twin": '"""One twin."""\n\n\ndef canary_twin() -> int:\n    return 1\n',
                "second_twin": '"""The other twin."""\n\n\ndef canary_twin() -> int:\n    return 2\n',
            },
            expected="NAME002",
        ),
        "ret ": Canary(modules={"retired": f'"""The {retired_word()} client."""\n'}, expected="RET001"),
        "deps": Canary(
            modules={"undeclared": '"""Undeclared package."""\n\nimport canary_missing_package\n'}, expected="DEP001"
        ),
    }
