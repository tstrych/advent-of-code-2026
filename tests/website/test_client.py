"""The website client: what it sends, where it saves the input and the puzzle, and that it fetches the input once."""

from __future__ import annotations

from urllib.parse import parse_qs

import pytest

from config.settings import settings
from tests.website.conftest import FAKE_COOKIE, FakeWebsite, year_url
from tools.day_files import input_dir, input_files, output_dir
from tools.website import api

DAY = 4
INPUT_PATH = f"day/{DAY}/input"
PUZZLE_PATH = f"day/{DAY}"
PUZZLE_INPUT = "12 34\n56 78\n"
TWO_PARTS = (
    "<html><article><h2>--- Day 4 ---</h2><p>Find the <em>sum</em>.</p></article>"
    "<p>outside</p><article><h2>--- Part Two ---</h2><p>Now the product.</p></article></html>"
)
FORM_ANSWER = "123"

pytestmark = pytest.mark.usefixtures("scratch_days")


@pytest.mark.unit
def test_get_sends_cookie_and_user_agent(fake_website: FakeWebsite) -> None:
    """A GET goes to the configured year's page with the session cookie and the configured user agent."""
    fake_website.pages[INPUT_PATH] = PUZZLE_INPUT
    assert api.get_page(INPUT_PATH) == PUZZLE_INPUT
    sent = fake_website.requests[0]
    assert sent.full_url == year_url() + INPUT_PATH
    assert sent.get_header("Cookie") == f"session={FAKE_COOKIE}"
    assert sent.get_header("User-agent") == settings().website.user_agent
    assert sent.get_method() == "GET"


@pytest.mark.unit
def test_post_encodes_the_form(fake_website: FakeWebsite) -> None:
    """A POST carries the form url-encoded, with the same cookie."""
    answer_path = f"day/{DAY}/answer"
    fake_website.pages[answer_path] = "ok"
    assert api.post_form(answer_path, {"level": 2, "answer": FORM_ANSWER}) == "ok"
    sent = fake_website.requests[0]
    assert sent.get_method() == "POST"
    assert isinstance(sent.data, bytes)
    assert parse_qs(sent.data.decode()) == {"level": ["2"], "answer": [FORM_ANSWER]}
    assert sent.get_header("Cookie") == f"session={FAKE_COOKIE}"


@pytest.mark.functional
def test_input_is_fetched_once(fake_website: FakeWebsite, capsys: pytest.CaptureFixture[str]) -> None:
    """The first call saves input.txt; the second finds it cached and asks Advent of Code nothing."""
    fake_website.pages[INPUT_PATH] = PUZZLE_INPUT
    input_dir(DAY).mkdir(parents=True)
    api.fetch_input(DAY)
    api.fetch_input(DAY)
    assert input_files(DAY).real_input.read_text() == PUZZLE_INPUT
    assert fake_website.paths() == [INPUT_PATH]
    printed = capsys.readouterr().out
    assert f"saved input ({len(PUZZLE_INPUT)} chars)" in printed
    assert "cached" in printed


@pytest.mark.functional
def test_empty_cached_input_is_fetched_again(fake_website: FakeWebsite) -> None:
    """A blank input.txt (an interrupted download) does not count as cached."""
    fake_website.pages[INPUT_PATH] = PUZZLE_INPUT
    input_dir(DAY).mkdir(parents=True)
    input_files(DAY).real_input.write_text("\n")
    api.fetch_input(DAY)
    assert input_files(DAY).real_input.read_text() == PUZZLE_INPUT


@pytest.mark.functional
def test_puzzle_keeps_only_the_articles(fake_website: FakeWebsite, capsys: pytest.CaptureFixture[str]) -> None:
    """puzzle.md holds both parts' articles as markdown, nothing outside them, and the report counts the parts."""
    fake_website.pages[PUZZLE_PATH] = TWO_PARTS
    input_dir(DAY).mkdir(parents=True)
    api.fetch_puzzle(DAY)
    markdown = input_files(DAY).puzzle.read_text()
    assert "## --- Day 4 ---" in markdown
    assert "**sum**" in markdown
    assert "## --- Part Two ---" in markdown
    assert "outside" not in markdown
    assert "(2 parts," in capsys.readouterr().out


@pytest.mark.functional
def test_cli_input_creates_the_day_folders(fake_website: FakeWebsite, monkeypatch: pytest.MonkeyPatch) -> None:
    """`advent-of-code-site input DAY` on a day without folders creates input/ and output/, then saves the input."""
    fake_website.pages[INPUT_PATH] = PUZZLE_INPUT
    monkeypatch.setattr("sys.argv", ["advent-of-code-site", "input", str(DAY)])
    api.main()
    assert input_files(DAY).real_input.read_text() == PUZZLE_INPUT
    assert output_dir(DAY).is_dir()
