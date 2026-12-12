"""Random and malformed text into the parsers of outside input: website pages and replies, and hook events."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from config.settings import project_root
from tools.day_files import day_dir
from tools.ops.hook_state import DayEdit, EditedFile, OtherEdit, RepoEdit, edited_paths
from tools.website import reply
from tools.website.article import ArticleToMarkdown
from tools.website.attempts import Verdict

pytestmark = pytest.mark.fuzz

FUZZ_EXAMPLES = 150
SHORT_TEXT = 20
MANY_PIECES = 30
LAST_DAY_FOLDER = 99
HTML_PIECES = ("<article>", "</article>", "<pre>", "</pre>", "<code>", "</code>", "<em>", "</em>", "<p>", "<", ">")
REPLY_PIECES = ("<article>", "</article>", "<p>", "That's the right answer", "too high", "You have ", " left")
PATH_PIECES = ("days/day", "/", "0", "7", "12", "x", ".py", "tests/", "")
EVENT_KEYS = ("tool_input", "tool_name", "file_path", "notebook_path")


def joined(pieces: tuple[str, ...]) -> st.SearchStrategy[str]:
    """Text built from known fragments mixed with arbitrary short text."""
    fragment = st.sampled_from(pieces) | st.text(max_size=SHORT_TEXT)
    return st.lists(fragment, max_size=MANY_PIECES).map("".join)


def nested(children: st.SearchStrategy[object]) -> st.SearchStrategy[object]:
    """Small lists and objects of JSON values."""
    keys = st.text(max_size=SHORT_TEXT)
    return st.lists(children, max_size=3) | st.dictionaries(keys, children, max_size=3)


short_texts = st.text(max_size=SHORT_TEXT)
json_scalars = st.one_of(st.none(), st.booleans(), st.integers(), short_texts)
hook_events = st.dictionaries(st.sampled_from(EVENT_KEYS), st.recursive(json_scalars, nested, max_leaves=10))


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(joined(HTML_PIECES))
def test_article_to_markdown_never_raises(page: str) -> None:
    """Any text converts to markdown ending in exactly one newline."""
    converter = ArticleToMarkdown()
    converter.feed(page)
    converter.close()
    markdown = converter.markdown()
    assert markdown.endswith("\n")
    assert not markdown.endswith("\n\n")


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(joined(REPLY_PIECES))
def test_reply_verdict_is_always_a_known_verdict(page: str) -> None:
    """Any page gives one of the Verdict values; only a rate limit carries a detail (the wait)."""
    found = reply.verdict(page)
    assert found.verdict in set(Verdict)
    assert found.verdict is Verdict.RATE_LIMITED or not found.detail


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(hook_events)
def test_hook_event_file_path_never_raises(event: dict[str, object]) -> None:
    """Any event JSON yields its edited paths (none, or non-empty strings), each classified without raising."""
    paths = edited_paths(event)
    assert all(isinstance(path, str) and path for path in paths)
    for path in paths:
        assert isinstance(EditedFile(path=path).classified(), DayEdit | RepoEdit | OtherEdit)


@hypothesis_settings(max_examples=FUZZ_EXAMPLES)
@given(joined(PATH_PIECES))
def test_hook_day_edits_are_two_digit_days(path: str) -> None:
    """A day edit names a day 0..99, and only for a path inside its days/dayNN/ folder."""
    edit = EditedFile(path=path).classified()
    if isinstance(edit, DayEdit):
        folder = day_dir(edit.day).relative_to(project_root())
        assert 0 <= edit.day <= LAST_DAY_FOLDER
        assert f"{folder}/" in path
