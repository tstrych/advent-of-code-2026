"""NEED PACKAGE requests: an agent asking for a package, or a solution importing one that is not installed.

The solver stops the part on either; the request becomes the e-mailed reason the user approves with `uv add`.
"""

from __future__ import annotations

from config.sections.automation import PipelineSettings
from config.settings import settings


def package_request(text: str, pipeline: PipelineSettings) -> str:
    """Failure reason for a NEED PACKAGE request (what the user approves by email)."""
    marker = pipeline.need_package_marker
    _, found, after = text.partition(marker)
    detail = (after if found else text).strip()[: pipeline.package_detail_chars]
    return f"{pipeline.package_request_prefix}{detail}  (approve: `uv add <name>` in the project, then rerun)"


class NoMissingModuleError(LookupError):
    """The text holds no "No module named '...'" error naming a valid dotted module."""


def missing_module(text: str) -> str:
    """The dotted module name of the first "No module named '...'" error in `text`; NoMissingModuleError if none."""
    opening = "No module named '"
    _, found, rest = text.partition(opening)
    name = rest.partition("'")[0]
    if not (found and name and all(map(str.isidentifier, name.split(".")))):
        raise NoMissingModuleError(
            f"expected {opening}<dotted.name>' in {text[-settings().pipeline.excerpt_chars :]!r}"
        )
    return name


def requested_package(reply: str, check_output: str, marker: str) -> str:
    """The implementer's NEED PACKAGE text, or one built from a "No module named" error.

    NoMissingModuleError when the implementer asked for nothing and nothing is missing.
    """
    if marker in reply:
        return reply
    return f"{marker} {missing_module(check_output + reply)}: solution imports it, not installed"
