"""The quality gate, the Claude Code hooks and the test runner."""

from __future__ import annotations

from pydantic import Field, NonNegativeInt, PositiveFloat, PositiveInt

from config.sections.solving import Section


def manual_tool_purposes() -> dict[str, str]:
    """Dev tools run by hand, not by the gate, the tests, the hooks or CI: name -> one-line purpose."""
    return {
        "rope": (
            "refactoring: move and rename modules with every import rewritten; a library with no command line,"
            " driven from an editor plugin or uv run python (rope.base.project.Project, rope.refactor.rename.Rename,"
            " rope.refactor.move.create_move)"
        ),
        "wily": "trends: maintainability and complexity per commit (uv run wily build lib tools; wily report)",
        "pip-licenses": "licence audit of every locked dependency (uv run pip-licenses --order=license)",
    }


class LintSettings(Section):
    """advent-of-code-lint thresholds and the homes the custom rules allow."""

    repo_paths: tuple[str, ...] = ("config", "lib", "tools", ".claude/hooks", "tests", "days")
    package_roots: tuple[str, ...] = ("config", "lib", "tools", "tests", "days")
    max_issues: PositiveInt = 15
    max_module_lines: PositiveInt = 200
    max_modules_per_package: PositiveInt = 8
    comment_preview: PositiveInt = 60
    skipped_dirs: tuple[str, ...] = (".venv", "__pycache__")
    package_ignored_parts: tuple[str, ...] = ("__pycache__", ".venv", "template", "input", "output")
    constant_homes: tuple[str, ...] = (
        "config/**",
        "days/*/solution/constants.py",
        "tests/**",
        "days/*/tests/**",
    )
    none_homes: tuple[str, ...] = ("tests/**", "days/*/tests/**")
    none_allowed: tuple[str, ...] = ("tools/website/article.py::ArticleToMarkdown.handle_starttag",)
    exit_homes: tuple[str, ...] = ("tools/runtime.py",)
    misplaced_tests: tuple[str, ...] = ("**/days/*/solution/**/test_*.py",)
    solution_folder_part: str = "/solution/"
    unit_tests_folder_part: str = "/tests/unit/"
    falsy_homes: tuple[str, ...] = ("tests/**", "days/*/tests/**")
    falsy_allowed: tuple[str, ...] = (
        ".claude/hooks/quality_hooks.py::after_edit",
        ".claude/hooks/quality_hooks.py::before_stop",
    )
    forbidden_module_names: tuple[str, ...] = ("utils", "helpers", "misc", "common", "stuff", "base", "core", "shared")
    module_name_allowed: tuple[str, ...] = ()
    shared_names: tuple[str, ...] = (
        "main",
        "parse",
        "part1",
        "part2",
        "explore",
        "gen",
        "brute[0-9]",
        "test_*",
        "pytest_*",
    )
    name_namespaces: tuple[str, ...] = ("days/*",)
    retired_names: dict[str, str] = Field(default_factory=lambda: {"aoc": "advent-of-code"})
    retired_names_exempt: tuple[str, ...] = (
        "config/sections/quality.py",
        "uv.lock",
        "docs/PROMPTS.md",
        "days/*/output/AGENT_LOG.md",
        "days/*/output/emails/*",
    )
    manual_tools: dict[str, str] = Field(default_factory=manual_tool_purposes)
    check_command: str = "check"
    mypy_no_files: str = "There are no .py[i] files"
    python_location: str = ".py:"
    deptry_code_prefix: str = "DEP"
    deptry_code_digits: PositiveInt = 3


class HookSettings(Section):
    """.claude/hooks/quality_hooks.py: timeouts, report sizes and the hints fed back to Claude."""

    max_blocks: PositiveInt = 3
    block_exit_code: PositiveInt = 2
    ruff_timeout_s: PositiveFloat = 20
    examples_timeout_s: PositiveFloat = 60
    check_timeout_s: PositiveFloat = 200
    quality_timeout_s: PositiveFloat = 100
    tests_timeout_s: PositiveFloat = 150
    ruff_report_chars: PositiveInt = 600
    report_chars: PositiveInt = 1500
    repo_code_dirs: tuple[str, ...] = ("config", "lib", "tools", "tests", ".claude/hooks")
    repo_files: tuple[str, ...] = (
        "days/conftest.py",
        "days/__init__.py",
        "pyproject.toml",
        "tach.toml",
        ".flake8",
        "_typos.toml",
        ".pre-commit-config.yaml",
    )
    edited_path_keys: tuple[str, ...] = ("file_path", "notebook_path")
    examples_hint: str = (
        "Examples: the day's examples must reproduce output/answers.json (advent-of-code-check N --examples)."
    )
    tests_hint: str = "Tests (advent-of-code-test, as prek runs it): fix the code, or the test if the change was meant."
    day_tests_hint: str = (
        "Day tests: fix a real bug in the solution; add the missing kinds or cases for coverage; never weaken a test."
    )
    slow_hint: str = "If SLOW: change the algorithm (see CLAUDE.md escape routes), don't micro-optimise."
    quality_hint: str = "Quality (advent-of-code-lint, with tach): fix the reported lines (types, names, config, size)."


class TestingSettings(Section):
    """advent-of-code-test: runtime type checking, coverage floors and the per-day test phase."""

    required_day_kinds: tuple[str, ...] = ("smoke", "unit", "functional", "acceptance", "property", "fuzz")
    optional_day_kinds: tuple[str, ...] = ("component", "regression", "performance", "contract")
    test_plan_heading: str = "## Test plan"
    kind_heading_prefix: str = "### "
    kind_heading_separator: str = " — "
    min_reason_words: PositiveInt = 3
    day_coverage_floor: PositiveFloat = 90
    repo_coverage_floor: PositiveFloat = 95
    module_coverage_floor: PositiveFloat = 80
    module_coverage_exceptions: dict[str, PositiveFloat] = Field(default_factory=dict)
    coverage_ratchet_margin: PositiveFloat = 5
    fix_rounds: PositiveInt = 2
    replan_rounds: PositiveInt = 1
    solution_bug_prefix: str = "STUCK: solution bug"
    report_plugin: str = "tools.verify.kind_report"
    random_order_plugin: str = "randomly"
    day_test_files: str = "test_*.py"
    answers_tests: str = "tests/test_days.py"
    answers_day_option: str = "--answers-day"
    max_listed_failures: PositiveInt = 5
    scratch_prefix: str = ".advent-of-code-test-"
    scratch_root: str = ".pytest-tmp"
    kind_summary_file: str = "kinds.json"
    coverage_file: str = "coverage.json"
    coverage_data_file: str = ".coverage"
    coverage_data_variable: str = "COVERAGE_FILE"
    mutation_max_survivors: NonNegativeInt = 6
    day_mutation_floor: PositiveFloat = 80
    mutation_timeout_s: PositiveFloat = 900
    mutation_scratch: str = "mutation"
    mutation_record_file: str = "mutation.json"
    mutants_folder: str = "mutants"
    mutation_stats_file: str = "mutmut-cicd-stats.json"
    mutation_survivors_shown: PositiveInt = 10
    mutation_copied_folders: tuple[str, ...] = ("config", "lib", "tools")
    mutation_copied_files: tuple[str, ...] = (
        "days/__init__.py",
        "days/conftest.py",
        "tests/__init__.py",
        "tests/conftest.py",
        "tests/beartype_plugin.py",
        "tests/isolation.py",
        "tests/test_days.py",
        "pyproject.toml",
    )
    crosshair_condition_timeout_s: PositiveFloat = 2
    crosshair_run_timeout_s: PositiveFloat = 50
    check_budget_s: PositiveFloat = 20
    lint_budget_s: PositiveFloat = 45
    lint_budget_path: str = "lib"

    beartype_plugin: str = "tests.beartype_plugin"
    type_checked_packages: str = "config,lib,tools,days"
    coverage_options: tuple[str, ...] = (
        "--cov=config",
        "--cov=lib",
        "--cov=tools",
        "--cov-report=term-missing:skip-covered",
    )
