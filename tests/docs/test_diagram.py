"""The README's diagrams: drawn from the settings, tach.toml, the hook config and the workflows."""

from __future__ import annotations

import pytest

from config.settings import project_root, settings
from tools.ops.readme import diagrams as diagram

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
    flow = diagram.filled(settings().readme.nightly_template)
    testing = settings().testing
    assert settings().pipeline.plan_model in flow
    assert f"coverage ≥ {testing.day_coverage_floor:.0f}%" in flow
    assert f"≥ {testing.day_mutation_floor:.0f}% of mutants caught" in flow
    floors = diagram.filled(settings().readme.floors_template)
    assert f"≥ {testing.module_coverage_floor:.0f}%" in floors


@pytest.mark.functional
def test_gate_map_lists_hooks_and_workflows() -> None:
    """Every workflow file and the diagram's own hooks appear in the gate map."""
    drawn = diagram.gate_map()
    assert "advent-of-code-readme-check" in drawn
    for workflow in (project_root() / settings().readme.workflows_folder).glob("*.yml"):
        assert workflow.stem in drawn
