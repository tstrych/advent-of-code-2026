"""Read Advent of Code's answer page: which verdict it gives, and how long to wait when answers come too fast."""

from __future__ import annotations

from enum import StrEnum

from lib.parsing import strip_tags
from tools.website.attempts import Outcome, Verdict


class ReplyMarker(StrEnum):
    """Phrases of Advent of Code's answer page, checked in this order; each name is the Verdict it means."""

    RIGHT = "That's the right answer"
    TOO_HIGH = "too high"
    TOO_LOW = "too low"
    ALREADY_SOLVED = "Did you already complete it"


def _reply_text(html: str) -> str:
    """The tag-free text of the page's <article>, or the whole page when it has none."""
    _, opener, after_opener = html.partition("<article>")
    article, closer, _ = after_opener.partition("</article>")
    return strip_tags(article) if opener and closer else html


def _wait_time(reply: str) -> str:
    _, found, after = reply.partition("You have ")
    wait, ended, _ = after.partition(" left")
    return wait if found and ended and "\n" not in wait else "?"


def verdict(html: str) -> Outcome:
    """Classify the website's reply page: rate limited (with the wait), first ReplyMarker in <article>, else wrong."""
    reply = _reply_text(html)
    if "answer too recently" in reply:
        return Outcome(Verdict.RATE_LIMITED, _wait_time(reply))
    found = next((Verdict[marker.name] for marker in ReplyMarker if marker in reply), Verdict.WRONG)
    return Outcome(found)
