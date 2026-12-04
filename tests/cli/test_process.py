"""tools.process: the single subprocess wrapper, its check semantics and its hard time limit."""

from __future__ import annotations

import pytest

from config.settings import project_root
from tools.process import CommandFailedError, Completed, Expired, run_in_root, run_in_root_within
from tools.runtime import python_executable

pytestmark = pytest.mark.functional

SHORT_LIMIT_S = 0.5
AMPLE_LIMIT_S = 10
FAILING_STATUS = 3


def python(code: str) -> list[str]:
    """A command running one line of Python in the project's interpreter."""
    return [python_executable(), "-c", code]


def test_runs_in_the_project_root_without_colour() -> None:
    """The working directory is the project root and NO_COLOR is set."""
    completed = run_in_root(python("import os; print(os.getcwd()); print(os.environ['NO_COLOR'])"))
    assert completed.succeeded
    assert completed.stdout.split() == [str(project_root()), "1"]


def test_failure_is_a_status_not_an_error() -> None:
    """run_in_root reports the exit status; checked() turns it into CommandFailedError with stderr."""
    completed = run_in_root(python(f"import os; os.write(2, b'broken'); raise SystemExit({FAILING_STATUS})"))
    assert completed.status == FAILING_STATUS
    assert completed.output == "broken"
    with pytest.raises(CommandFailedError, match="broken"):
        completed.checked()


def test_the_time_limit_is_hard() -> None:
    """A command still running at its limit is killed and reported as Expired."""
    outcome = run_in_root_within(python("import time; time.sleep(30)"), SHORT_LIMIT_S)
    assert isinstance(outcome, Expired)
    assert outcome.timeout_s == SHORT_LIMIT_S


def test_quick_command_completes_in_time() -> None:
    """Within the limit, the result is the same Completed as run_in_root."""
    outcome = run_in_root_within(python("print('ok')"), AMPLE_LIMIT_S)
    assert isinstance(outcome, Completed)
    assert outcome.checked() == "ok"
