"""The README's diagrams block, drawn from the settings, tach.toml, the hook config and the workflows.

The nightly run, the ops map and the floors and limits table are config/diagrams templates filled from the settings
and the CI fixer's round limit; the ops map also draws every workflow with its triggers and jobs; the architecture is
tach.toml's modules and allowed imports (transitive arrows left out); the gate map lists the prek hooks per git stage.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterator, Mapping
from pathlib import Path

from config.settings import project_root, settings
from tools.ops.workflows import ci_fix_rounds, workflow_files, workflow_summary


def filled(template: str) -> str:
    """A template under config/diagrams with today's settings filled in: models, rounds, floors, schedule."""
    current = settings()
    pipeline, testing, lint = current.pipeline, current.testing, current.lint
    return (
        (project_root() / template)
        .read_text()
        .strip()
        .format(
            hour=current.schedule.hour,
            minute=current.schedule.minute,
            plan_model=pipeline.plan_model,
            impl_model=pipeline.impl_model,
            review_model=pipeline.review_model,
            max_rounds=pipeline.max_rounds,
            review_rounds=pipeline.review_rounds,
            part_timeout_s=current.limits.part_timeout_s,
            kinds=len(testing.required_day_kinds),
            kind_names=", ".join(testing.required_day_kinds),
            optional_names=", ".join(testing.optional_day_kinds),
            day_coverage=testing.day_coverage_floor,
            repo_coverage=testing.repo_coverage_floor,
            module_coverage=testing.module_coverage_floor,
            fix_rounds=testing.fix_rounds,
            replan_rounds=testing.replan_rounds,
            planner_opinions=pipeline.planner_opinions,
            max_submits=pipeline.max_submits,
            rate_limit_sleep_s=pipeline.rate_limit_sleep_s,
            budget_usd=pipeline.budget_usd,
            claude_timeout_s=pipeline.claude_timeout_s,
            ci_fix_rounds=ci_fix_rounds(),
            http_attempts=current.website.http_attempts,
            http_retry_wait_s=current.website.http_retry_wait_s,
            day_mutation=testing.day_mutation_floor,
            lib_survivors=testing.mutation_max_survivors,
            max_module_lines=lint.max_module_lines,
            max_modules=lint.max_modules_per_package,
        )
    )


def workflow_node(name: str, text: str) -> str:
    """One workflow as a Mermaid node: its file, jobs and triggers."""
    summary = workflow_summary(text)
    jobs, triggers = ", ".join(summary.jobs), ", ".join(summary.triggers)
    label = f"{name} · jobs: {jobs}<br/>on: {triggers}"
    return f'        {node_id(Path(name).stem.replace("-", "_"))}_workflow["{label}"]'


def operations() -> str:
    """The ops map: where a night's outcome goes (issue, PR, CI jobs, merge) and every workflow's triggers."""
    lines = [filled(settings().readme.operations_template), '    subgraph actions["GitHub Actions workflows"]']
    lines.extend(workflow_node(name, text) for name, text in workflow_files().items())
    lines.append("    end")
    return "\n".join(lines)


def module_graph() -> dict[str, set[str]]:
    """tach.toml's modules, each with the modules it may import."""
    source = project_root() / settings().readme.architecture_source
    declared = tomllib.loads(source.read_text())["modules"]
    return {module["path"]: set(module["depends_on"]) for module in declared}


def reachable(graph: Mapping[str, set[str]], start: str) -> set[str]:
    """Every module `start` reaches through one or more arrows."""
    seen: set[str] = set()
    frontier = list(graph.get(start, set()))
    while frontier:
        module = frontier.pop()
        if module not in seen:
            seen.add(module)
            frontier.extend(graph.get(module, set()))
    return seen


def direct_arrows(graph: Mapping[str, set[str]]) -> Iterator[str]:
    """Mermaid arrow lines left after dropping each one another path already implies (transitive reduction)."""
    for module in sorted(graph):
        targets = graph[module]
        implied = set().union(*(reachable(graph, target) for target in targets))
        for target in sorted(targets - implied):
            yield f"    {node_id(module)} --> {node_id(target)}"


def node_id(module: str) -> str:
    """A Mermaid-safe node id for a dotted module path."""
    return module.replace(".", "_")


def architecture() -> str:
    """Tach's layers as a Mermaid graph: an arrow means 'may import'."""
    graph = module_graph()
    nodes = [f'    {node_id(module)}["{module}"]' for module in sorted(graph)]
    return "\n".join(["flowchart LR", *nodes, *direct_arrows(graph)])


def declared_stages(config_text: str) -> dict[str, list[str]]:
    """Each hook id with its git stages: its `stages:` line, else every stage in settings().readme.git_stages."""
    hook_stages: dict[str, list[str]] = {}
    hook_ids: list[str] = []
    for line in config_text.splitlines():
        key, _, rest = line.strip().removeprefix("- ").partition(": ")
        if key == "id":
            hook_ids.append(rest.strip())
            hook_stages[hook_ids[-1]] = list(settings().readme.git_stages)
        elif key == "stages" and hook_ids:
            listed = rest.strip("[] ").split(",")
            hook_stages[hook_ids[-1]] = [stage.strip() for stage in listed]
    return hook_stages


def hooks_by_stage() -> dict[str, list[str]]:
    """Prek hook ids per git stage, in the order the hook config lists them."""
    source = project_root() / settings().readme.hooks_source
    stages: dict[str, list[str]] = {stage: [] for stage in settings().readme.git_stages}
    for hook, named in declared_stages(source.read_text()).items():
        for stage in named:
            stages.setdefault(stage, []).append(hook)
    return stages


def gate_map() -> str:
    """Where the gate runs: each git stage with its hooks, and the GitHub workflows that run on PRs and schedules."""
    lines = ["flowchart LR", '    edit(["edit"]) --> pre_commit', "    pre_commit --> pre_push", "    pre_push --> ci"]
    for stage, hooks in hooks_by_stage().items():
        subgraph = node_id(stage.replace("-", "_"))
        lines.extend(
            (f'    subgraph {subgraph}["git {stage}"]', f'        {subgraph}_hooks["{" · ".join(hooks)}"]', "    end")
        )
    workflows = sorted((project_root() / settings().readme.workflows_folder).glob("*.yml"))
    names = " · ".join(workflow.stem for workflow in workflows)
    lines.extend(('    subgraph ci["GitHub Actions"]', f'        ci_workflows["{names}"]', "    end"))
    return "\n".join(lines)


def diagrams_block() -> str:
    """The diagrams block's body: five titled sections."""
    marks = settings().readme
    sections = (
        ("How a night works", f"```mermaid\n{filled(marks.nightly_template)}\n```"),
        ("Operations: issues, pull requests, CI and retries", f"```mermaid\n{operations()}\n```"),
        ("Architecture: who may import whom (tach)", f"```mermaid\n{architecture()}\n```"),
        ("Where the gate runs", f"```mermaid\n{gate_map()}\n```"),
        ("Floors and limits (from config/)", filled(marks.floors_template)),
    )
    return "\n\n".join(f"#### {title}\n\n{section}" for title, section in sections)
