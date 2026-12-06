"""The README's diagrams, generated from what the repository really is, so they cannot drift from it.

usage: aoc-diagram [--check]
  Rewrites the block between settings().diagram's markers in README.md: the nightly run and the floors and limits
  table (config/diagrams/nightly.mmd and floors.md filled from the settings), the architecture (tach.toml's modules
  and allowed imports, transitive arrows left out) and where the gate runs (prek hooks per git stage, workflows).
  Exit 1 when the README changed (the commit hook then stops so the new README is staged) or, with --check, when
  it is out of date.
"""

from __future__ import annotations

import argparse
import tomllib
from collections.abc import Iterator, Mapping

from config.settings import project_root, settings
from tools.runtime import exit_with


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
            day_mutation=testing.day_mutation_floor,
            lib_survivors=testing.mutation_max_survivors,
            max_module_lines=lint.max_module_lines,
            max_modules=lint.max_modules_per_package,
        )
    )


def module_graph() -> dict[str, set[str]]:
    """tach.toml's modules, each with the modules it may import."""
    source = project_root() / settings().diagram.architecture_source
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
    """Each hook id with its git stages: its `stages:` line, else every stage in settings().diagram.git_stages."""
    hook_stages: dict[str, list[str]] = {}
    hook_ids: list[str] = []
    for line in config_text.splitlines():
        key, _, rest = line.strip().removeprefix("- ").partition(": ")
        if key == "id":
            hook_ids.append(rest.strip())
            hook_stages[hook_ids[-1]] = list(settings().diagram.git_stages)
        elif key == "stages" and hook_ids:
            listed = rest.strip("[] ").split(",")
            hook_stages[hook_ids[-1]] = [stage.strip() for stage in listed]
    return hook_stages


def hooks_by_stage() -> dict[str, list[str]]:
    """Prek hook ids per git stage, in the order the hook config lists them."""
    source = project_root() / settings().diagram.hooks_source
    stages: dict[str, list[str]] = {stage: [] for stage in settings().diagram.git_stages}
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
    workflows = sorted((project_root() / settings().diagram.workflows_folder).glob("*.yml"))
    names = " · ".join(workflow.stem for workflow in workflows)
    lines.extend(('    subgraph ci["GitHub Actions"]', f'        ci_workflows["{names}"]', "    end"))
    return "\n".join(lines)


def diagrams_block() -> str:
    """The whole generated block, markers included."""
    marks = settings().diagram
    sections = (
        ("How a night works", f"```mermaid\n{filled(marks.nightly_template)}\n```"),
        ("Architecture: who may import whom (tach)", f"```mermaid\n{architecture()}\n```"),
        ("Where the gate runs", f"```mermaid\n{gate_map()}\n```"),
        ("Floors and limits (from config/)", filled(marks.floors_template)),
    )
    body = "\n\n".join(f"#### {title}\n\n{section}" for title, section in sections)
    return f"{marks.start_marker}\n{body}\n{marks.end_marker}"


def updated_readme(readme: str) -> str:
    """The README with its generated block replaced (ValueError when the markers are missing)."""
    marks = settings().diagram
    head, start, rest = readme.partition(marks.start_marker)
    _, end, tail = rest.partition(marks.end_marker)
    if not (start and end):
        raise ValueError(f"README needs the lines {marks.start_marker!r} and {marks.end_marker!r}")
    return f"{head}{diagrams_block()}{tail}"


def main() -> None:
    """CLI entry point: regenerate (or with --check only compare) the README's diagrams; exit 1 when they differ."""
    parser = argparse.ArgumentParser(prog="aoc-diagram", description=__doc__, allow_abbrev=False)
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    parser.add_argument("--check", action="store_true", help="only report whether the README is up to date")
    check_only = parser.parse_args().check
    readme_path = project_root() / settings().diagram.readme
    readme = readme_path.read_text()
    fresh = updated_readme(readme)
    if fresh == readme:
        exit_with(0)
    if not check_only:
        readme_path.write_text(fresh)
    print(f"{settings().diagram.readme}: diagrams {'out of date, run aoc-diagram' if check_only else 'regenerated'}")
    exit_with(1)


if __name__ == "__main__":
    main()
