"""Read Advent of Code's pages: an answer's verdict, the wait when answers come too fast, the accepted answers."""

from __future__ import annotations

from enum import StrEnum

from config.settings import settings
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
        return Outcome(verdict=Verdict.RATE_LIMITED, detail=_wait_time(reply))
    found = next((Verdict[marker.name] for marker in ReplyMarker if marker in reply), Verdict.WRONG)
    return Outcome(verdict=found)


class WebsiteUnreachableError(Exception):
    """Advent of Code did not answer: every attempt timed out or lost its connection."""


def day_page_answers(html: str) -> list[str]:
    """The answers a day page shows as accepted ("Your puzzle answer was …"), in part order."""
    website = settings().website
    chunks = html.split(website.accepted_answer_opening)[1:]
    return [chunk.partition(website.accepted_answer_closing)[0] for chunk in chunks]


def settled(day_page: str, part: int, answer: str) -> Outcome:
    """An "already solved" reply judged by the day page: right when `answer` is the part's accepted one, else wrong."""
    accepted = day_page_answers(day_page)
    if len(accepted) >= part and accepted[part - 1] == answer:
        return Outcome(verdict=Verdict.RIGHT, detail="accepted earlier, confirmed on the day page")
    return Outcome(verdict=Verdict.WRONG, detail="not the answer the day page shows as accepted")
