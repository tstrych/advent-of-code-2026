"""aoc-diagram: the README's diagrams are generated from the code and the gate fails when they are stale."""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from tools.ops import diagram

HOOK_CONFIG = """repos:
  - repo: local
    hooks:
      - id: everywhere
        entry: uv run a
      - id: only-push
        stages: [pre-push]
      - id: both-listed
        stages: [pre-commit, pre-push]
"""


@pytest.mark.unit
def test_transitive_arrows_are_dropped() -> None:
    """A → b → c makes a → c implied, so only the two direct arrows are drawn."""
    graph = {"a": {"b", "c"}, "b": {"c"}, "c": set()}
    assert list(diagram.direct_arrows(graph)) == ["    a --> b", "    b --> c"]


@pytest.mark.unit
def test_independent_arrows_are_kept() -> None:
    """Two targets with no path between them both stay."""
    graph = {"a": {"b", "c"}, "b": set(), "c": set()}
    assert list(diagram.direct_arrows(graph)) == ["    a --> b", "    a --> c"]


@pytest.mark.unit
def test_hooks_without_stages_run_in_every_stage() -> None:
    """A hook with no `stages:` line runs at every installed git stage; a listed one only at its own."""
    assert diagram.declared_stages(HOOK_CONFIG) == {
        "everywhere": ["pre-commit", "pre-push"],
        "only-push": ["pre-push"],
        "both-listed": ["pre-commit", "pre-push"],
    }


@pytest.mark.functional
def test_architecture_draws_every_tach_module() -> None:
    """Each module tach knows is a node, labelled with its dotted path."""
    drawn = diagram.architecture()
    for module in diagram.module_graph():
        assert f'{diagram.node_id(module)}["{module}"]' in drawn


@pytest.mark.functional
def test_nightly_flow_follows_the_settings() -> None:
    """The nightly diagram is filled from the settings, so a model or floor change shows up in the README."""
    flow = diagram.filled(settings().diagram.nightly_template)
    testing = settings().testing
    assert settings().pipeline.plan_model in flow
    assert f"coverage ≥ {testing.day_coverage_floor:.0f}%" in flow
    assert f"≥ {testing.day_mutation_floor:.0f}% of mutants caught" in flow
    floors = diagram.filled(settings().diagram.floors_template)
    assert f"≥ {testing.module_coverage_floor:.0f}%" in floors


@pytest.mark.functional
def test_gate_map_lists_hooks_and_workflows() -> None:
    """Every workflow file and the diagram's own hooks appear in the gate map."""
    drawn = diagram.gate_map()
    assert "aoc-diagram-check" in drawn
    for workflow in (project_root() / settings().diagram.workflows_folder).glob("*.yml"):
        assert workflow.stem in drawn


@pytest.mark.functional
def test_only_the_generated_block_is_replaced() -> None:
    """Text before and after the markers is kept; what is between them is regenerated."""
    marks = settings().diagram
    lines = ["intro", marks.start_marker, "stale", marks.end_marker, "outro", ""]
    readme = "\n".join(lines)
    fresh = diagram.updated_readme(readme)
    assert fresh.startswith(f"intro\n{marks.start_marker}\n#### How a night works")
    assert fresh.endswith(f"{marks.end_marker}\noutro\n")
    assert "stale" not in fresh


@pytest.mark.fuzz
def test_readme_without_markers_is_refused() -> None:
    """Without both markers there is nowhere to write: a ValueError naming them."""
    start = settings().diagram.start_marker
    with pytest.raises(ValueError, match="diagrams:end"):
        diagram.updated_readme(f"{start}\nno end marker\n")


@pytest.mark.regression
def test_readme_diagrams_match_the_code() -> None:
    """The committed README is what aoc-diagram generates now: a stale diagram fails the gate everywhere."""
    readme = (project_root() / settings().diagram.readme).read_text()
    assert diagram.updated_readme(readme) == readme, "README diagrams are stale: run uv run aoc-diagram"


class DiagramExitedError(Exception):
    """Raised by the stand-in for exit_with, carrying the status."""


def diagram_exit(status: int) -> None:
    """Stands in for exit_with without ending the test process."""
    raise DiagramExitedError(status)


@pytest.mark.functional
def test_check_passes_on_a_current_readme(monkeypatch: pytest.MonkeyPatch) -> None:
    """aoc-diagram --check exits 0 when nothing would change."""
    monkeypatch.setattr("sys.argv", ["aoc-diagram", "--check"])
    monkeypatch.setattr(diagram, "exit_with", diagram_exit)
    with pytest.raises(DiagramExitedError, match="0"):
        diagram.main()
