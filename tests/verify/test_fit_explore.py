"""The scaling arithmetic (durations, exponent fit, acceleration, noise) and the explore command's capped output."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from config.settings import settings
from tests.verify import toy_solution
from tools.day_files import SolutionFiles
from tools.process import run_in_root
from tools.runner.wire import TimedOut
from tools.runtime import python_executable
from tools.verify import explore, fit, scale

DAY = 96
EXAMPLE = "example1.txt"
TOY_TEXT = "1 2\n3\n"
MINUTES = 90
SLOW_SECONDS = 0.01
TINY_SECONDS = 0.001
MAX_LINES = 3
CUT_TEXT_LINES = 10
QUADRATIC_POINTS = ((10, 1.0), (20, 4.0), (40, 16.0))
DURATIONS = (
    (0.5, "0.50s"),
    (MINUTES, "1.5m"),
    (7200, "2.0h"),
    (172_800, "2.0d"),
    (63_072_000, "2.0y"),
)


@pytest.fixture
def reread_verify_settings() -> Iterator[None]:
    """Settings re-read from the environment set by the test, and again after it."""
    settings.cache_clear()
    yield
    settings.cache_clear()


@pytest.mark.unit
@pytest.mark.parametrize(("seconds", "printed"), DURATIONS)
def test_durations_use_the_largest_unit(seconds: float, printed: str) -> None:
    """The largest unit the duration reaches, with one decimal; seconds keep two."""
    assert fit.format_estimate(seconds) == printed


@pytest.mark.unit
def test_quadratic_timings_fit_exponent_two() -> None:
    """A runtime of n^2 fits k = 2, and each local slope is 2 as well."""
    exponent, slopes = fit.fit_exponent(list(QUADRATIC_POINTS))
    assert exponent == pytest.approx(2)
    assert slopes == pytest.approx([2, 2])


@pytest.mark.unit
def test_growing_slopes_accelerate() -> None:
    """A last slope well above the first is exponential-looking growth; a steady one is not."""
    assert fit.is_accelerating([1.0, 3.0])
    assert not fit.is_accelerating([2.0, 2.0])
    assert not fit.is_accelerating([5.0])


@pytest.mark.unit
def test_points_below_the_noise_floor_are_dropped() -> None:
    """Timings under settings().verify.scale_noise_s carry no signal."""
    assert fit.above_noise([(1, TINY_SECONDS), (2, SLOW_SECONDS)]) == [(2, SLOW_SECONDS)]


@pytest.mark.unit
def test_no_point_at_all_may_mean_too_slow() -> None:
    """advent-of-code-measure-scaling with no timing at all admits the part may already be too slow."""
    probe = scale.Probe(label="n", budget=1, run_at=lambda _size: TimedOut())
    summary, passed = scale.summarize(probe, [CUT_TEXT_LINES], [], scale.NoTarget())
    assert summary.endswith("(or it's already too slow)")
    assert not passed


@pytest.mark.unit
def test_short_output_is_shown_whole() -> None:
    """Output within the caps is printed as it is."""
    assert explore.capped_output("a\nb") == "a\nb"


@pytest.mark.unit
@pytest.mark.usefixtures("reread_verify_settings")
def test_long_output_is_cut_with_a_note(monkeypatch: pytest.MonkeyPatch) -> None:
    """Past explore_max_lines the output stops and says how big the full summary was."""
    monkeypatch.setenv("ADVENT_OF_CODE_VERIFY__EXPLORE_MAX_LINES", str(MAX_LINES))
    text = "\n".join(str(number) for number in range(CUT_TEXT_LINES))
    shown, note = explore.capped_output(text).rsplit("\n", 1)
    assert shown == "0\n1\n2"
    assert note == f"... cut ({CUT_TEXT_LINES} lines, {len(text)} chars): return a smaller summary"


@pytest.fixture
def explorable_day(project_scratch: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """advent-of-code-explore-input runs tests/verify/toy_solution.py's explore() on an example in a scratch folder."""
    module_file = Path(toy_solution.__file__)
    (project_scratch / EXAMPLE).write_text(TOY_TEXT)
    monkeypatch.setattr(explore, "solution_files", lambda _day: SolutionFiles(solve=module_file, explore=module_file))
    monkeypatch.setattr(explore, "solution_module", lambda _day, _name: toy_solution.__name__)
    monkeypatch.setattr(explore, "input_dir", lambda _day: project_scratch)
    return project_scratch


@pytest.mark.functional
@pytest.mark.usefixtures("explorable_day")
def test_explore_prints_the_summary(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A dict summary is pretty-printed."""
    monkeypatch.setattr("sys.argv", ["advent-of-code-explore-input", str(DAY), EXAMPLE])
    explore.main()
    assert capsys.readouterr().out.strip() == "{'ints': 3, 'lines': 2}"


@pytest.mark.functional
@pytest.mark.usefixtures("explorable_day")
def test_text_summary_is_printed_as_is(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A str summary is printed without quotes."""
    monkeypatch.setattr(toy_solution, "explore", str.upper)
    monkeypatch.setattr("sys.argv", ["advent-of-code-explore-input", str(DAY), EXAMPLE])
    explore.main()
    assert capsys.readouterr().out == TOY_TEXT.upper()


@pytest.mark.functional
def test_day_without_explore_module_is_refused() -> None:
    """With no solution/explore.py the command stops with a usage error naming the day."""
    completed = run_in_root([python_executable(), "-m", explore.__name__, str(DAY)])
    assert not completed.succeeded
    assert f"day {DAY} has no solution/explore.py" in completed.stderr
