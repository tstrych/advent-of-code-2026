"""An unreliable connection: timeouts are retried, a lost submit reply is settled from the day page."""

from __future__ import annotations

import pytest

from config.settings import settings
from tests.website.conftest import FakeWebsite
from tools.answers import Part, load_answers
from tools.website import api, reply
from tools.website.attempts import AttemptLog, Verdict

DAY = 8
PAGE_PATH = f"day/{DAY}"
ANSWER_PATH = f"day/{DAY}/answer"
ANSWER = "npwsk"
OTHER_ANSWER = "cjnrs"
ALREADY_SOLVED_PAGE = (
    "<article><p>You don't seem to be solving the right level.  Did you already complete it?</p></article>"
)
SOLVED_DAY_PAGE = (
    "<main><article>Part one</article><p>Your puzzle answer was <code>first</code>.</p>"
    f"<article>Part two</article><p>Your puzzle answer was <code>{ANSWER}</code>.</p></main>"
)

pytestmark = pytest.mark.usefixtures("scratch_days")


@pytest.mark.unit
def test_timeout_is_retried(fake_website: FakeWebsite) -> None:
    """A request that times out is sent again after the configured wait, and its page is returned."""
    fake_website.pages[PAGE_PATH] = SOLVED_DAY_PAGE
    fake_website.timeouts = settings().website.http_attempts - 1
    assert api.get_page(PAGE_PATH) == SOLVED_DAY_PAGE
    assert len(fake_website.requests) == settings().website.http_attempts
    assert set(fake_website.waits) == {settings().website.http_retry_wait_s}


@pytest.mark.unit
def test_unreachable_after_every_attempt(fake_website: FakeWebsite) -> None:
    """Every attempt timing out raises WebsiteUnreachableError naming the path and the attempts."""
    attempts = settings().website.http_attempts
    fake_website.timeouts = attempts
    with pytest.raises(reply.WebsiteUnreachableError, match=f"{PAGE_PATH} .* {attempts} attempts"):
        api.get_page(PAGE_PATH)


@pytest.mark.unit
def test_day_page_lists_accepted_answers() -> None:
    """The day page lists the accepted answers in part order."""
    assert reply.day_page_answers(SOLVED_DAY_PAGE) == ["first", ANSWER]


@pytest.mark.functional
def test_already_solved_and_accepted_is_right(fake_website: FakeWebsite) -> None:
    """A retried submit whose first try was accepted: confirmed on the day page, recorded right and expected."""
    fake_website.pages[ANSWER_PATH] = ALREADY_SOLVED_PAGE
    fake_website.pages[PAGE_PATH] = SOLVED_DAY_PAGE
    outcome = api.submit(DAY, Part.TWO, ANSWER)
    assert outcome.verdict is Verdict.RIGHT
    assert load_answers(DAY) == {settings().paths.input_file: {Part.TWO.key: ANSWER}}
    assert [attempt.verdict for attempt in AttemptLog(DAY).for_part(Part.TWO)] == [Verdict.RIGHT]


@pytest.mark.functional
def test_already_solved_otherwise_is_wrong(fake_website: FakeWebsite) -> None:
    """An "already solved" reply for an answer other than the accepted one is wrong and never expected."""
    fake_website.pages[ANSWER_PATH] = ALREADY_SOLVED_PAGE
    fake_website.pages[PAGE_PATH] = SOLVED_DAY_PAGE
    outcome = api.submit(DAY, Part.TWO, OTHER_ANSWER)
    assert outcome.verdict is Verdict.WRONG
    assert not load_answers(DAY)
