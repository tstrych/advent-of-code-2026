"""Microwave buttons: one frozen record per kind, holding only what that kind needs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Append:
    """`[A]`: write the digits of A after the screen's digits."""

    digits: str


@dataclass(frozen=True)
class Multiply:
    """`[*A]`: multiply the screen by A."""

    factor: int


@dataclass(frozen=True)
class Divide:
    """`[/A]`: integer-divide the screen by A, which is greater than 0."""

    divisor: int


@dataclass(frozen=True)
class Replace:
    """`[A->B]`: replace every occurrence of A's digits on the screen with B's."""

    old_digits: str
    new_digits: str


@dataclass(frozen=True)
class Octal:
    """`[oct]`: read the screen's value written in base 8 as a decimal number."""


@dataclass(frozen=True)
class Backspace:
    """`[bksp]`: drop the screen's last digit."""


type Button = Append | Multiply | Divide | Replace | Octal | Backspace
