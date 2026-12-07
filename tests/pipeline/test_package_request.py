"""Regression: the package request quoted in the e-mail keeps the whole reply when the marker is missing."""

from __future__ import annotations

import pytest

from config.settings import settings
from tools.pipeline.solving.packages import NoMissingModuleError, missing_module, package_request

pytestmark = pytest.mark.unit


def test_reply_without_marker_is_kept_whole() -> None:
    """Nothing is cut from a reply that never wrote the NEED PACKAGE marker."""
    pipeline = settings().pipeline
    assert package_request("numpy is required for the grid", pipeline).startswith(
        f"{pipeline.package_request_prefix}numpy is required"
    )


def test_marker_and_prefix_text_are_dropped() -> None:
    """Only the text after the marker becomes the request."""
    pipeline = settings().pipeline
    reply = f"Tried hard. {pipeline.need_package_marker} sympy: exact algebra"
    assert package_request(reply, pipeline).startswith(f"{pipeline.package_request_prefix}sympy: exact algebra")


def test_missing_module_is_the_first_named() -> None:
    """The dotted name inside the first "No module named" error."""
    assert (
        missing_module("Traceback ... ModuleNotFoundError: No module named 'networkx.algorithms'")
        == "networkx.algorithms"
    )


@pytest.mark.parametrize("text", ["all good", "No module named 'not a name'"])
def test_no_missing_module_raises(text: str) -> None:
    """Text without a valid "No module named" error raises NoMissingModuleError."""
    with pytest.raises(NoMissingModuleError):
        missing_module(text)
