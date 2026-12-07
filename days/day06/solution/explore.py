"""Input analysis for day 6: node count, degree histogram, id range."""

from collections import Counter, defaultdict

type Adjacency = dict[int, set[int]]


def _adjacency(text: str) -> Adjacency:
    """Build the undirected adjacency of the wire manual."""
    neighbours_of: defaultdict[int, set[int]] = defaultdict(set)
    for line in text.split():
        head, _, tail = line.partition("-")
        for target_text in tail.split(","):
            neighbours_of[int(head)].add(int(target_text))
            neighbours_of[int(target_text)].add(int(head))
    return dict(neighbours_of)


def _degree_summary(adjacency: Adjacency) -> str:
    """Describe the degree histogram and the degree-2 lights."""
    degrees = Counter(len(neighbours) for neighbours in adjacency.values())
    corners = sorted(light for light in adjacency if len(adjacency[light]) == 2)
    return f"degree histogram {sorted(degrees.items())}\ndegree-2 nodes {corners}"


def explore(text: str) -> str:
    """Summarise the wire graph's size and degree distribution."""
    adjacency = _adjacency(text)
    wire_count = sum(len(neighbours) for neighbours in adjacency.values()) // 2
    line_count = len(text.split())
    sizes = f"nodes {len(adjacency)} wires {wire_count} lines {line_count}"
    id_range = f"ids {min(adjacency)}..{max(adjacency)}"
    return "\n".join([sizes, id_range, _degree_summary(adjacency)])
