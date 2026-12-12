"""Microwave buttons: one frozen record per kind, holding only what that kind needs."""

from lib.records import Record


class Append(Record):
    """`[A]`: write the digits of A after the screen's digits."""

    digits: str


class Multiply(Record):
    """`[*A]`: multiply the screen by A."""

    factor: int


class Divide(Record):
    """`[/A]`: integer-divide the screen by A, which is greater than 0."""

    divisor: int


class Replace(Record):
    """`[A->B]`: replace every occurrence of A's digits on the screen with B's."""

    old_digits: str
    new_digits: str


class Octal(Record):
    """`[oct]`: read the screen's value written in base 8 as a decimal number."""


class Backspace(Record):
    """`[bksp]`: drop the screen's last digit."""


type Button = Append | Multiply | Divide | Replace | Octal | Backspace
