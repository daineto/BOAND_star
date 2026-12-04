"""Exact prefix bounds for multiple nonnegative measures on a policy graph.

Unlike positive-cost evaluation, a cycle can be unbounded in one measure and
zero-cost in another. Collapse SCCs; a component is unbounded in a measure
exactly when it contains a positive internal edge in that measure.
"""
from dataclasses import dataclass
import heapq
import math

from .costs import nonnegative_cost


@dataclass
class PrefixBounds:
    minimum: tuple
    maximum: tuple
    successors: dict
    predecessors: dict
    cyclic: bool


def prefix_bounds(root, successors, costs, *, dimensions=2):
    """Evaluate reachable edges, all outcomes sharing the source action's costs.

    Missing successor entries are leaves with zero outgoing cost. Input maps
    are not mutated. A separate serial orders heap entries without ordering
    logical states. The traversal and SCC passes are iterative.
    """
    if type(dimensions) is not int or dimensions < 1:
        raise ValueError('Expected at least one measure')
    graph, reverse, weights = {}, {root: []}, {}
    frontier = [root]
    for state in frontier:
        children = tuple(dict.fromkeys(successors.get(state, ())))
        graph[state] = children
        row = costs[state] if children else (0,) * dimensions
        if len(row) != dimensions:
            raise ValueError('Wrong number of measure components')
        weights[state] = tuple(nonnegative_cost(value) for value in row)
        for child in children:
            if child not in reverse:
                reverse[child] = []
                frontier.append(child)
            reverse[child].append(state)

    # Kosaraju finishing order and reverse-graph components.
    seen, finished = {root}, []
    exhausted = object()
    stack = [(root, iter(graph[root]))]
    while stack:
        state, children = stack[-1]
        child = next(children, exhausted)
        if child is exhausted:
            finished.append(state)
            stack.pop()
        elif child not in seen:
            seen.add(child)
            stack.append((child, iter(graph[child])))
    component, members = {}, []
    for state in reversed(finished):
        if state in component:
            continue
        index = len(members)
        group = [state]
        component[state] = index
        for child in group:
            for parent in reverse[child]:
                if parent not in component:
                    component[parent] = index
                    group.append(parent)
        members.append(group)

    outgoing = [[] for _ in members]
    indegrees = [0 for _ in members]
    positive = [[False] * dimensions for _ in members]
    cyclic = any(len(group) > 1 for group in members)
    for state, children in graph.items():
        source = component[state]
        for child in children:
            target = component[child]
            if target == source:
                cyclic = True
                for d, cost in enumerate(weights[state]):
                    positive[source][d] |= cost > 0
            else:
                outgoing[source].append((target, weights[state]))
                indegrees[target] += 1

    ready = [i for i, degree in enumerate(indegrees) if degree == 0]
    for source in ready:
        for target, _ in outgoing[source]:
            indegrees[target] -= 1
            if indegrees[target] == 0:
                ready.append(target)

    minimum, maximum = [], []
    for d in range(dimensions):
        best, queue, serial = {root: 0}, [(0, 0, root)], 0
        while queue:
            distance, _, state = heapq.heappop(queue)
            if best[state] != distance:
                continue
            candidate = distance + weights[state][d]
            for child in graph[state]:
                if candidate < best.get(child, math.inf):
                    best[child] = candidate
                    serial += 1
                    heapq.heappush(queue, (candidate, serial, child))
        longest = {component[root]: 0}
        for source in ready:
            if positive[source][d]:
                longest[source] = math.inf
            for target, row in outgoing[source]:
                candidate = (math.inf if longest[source] == math.inf
                             else longest[source] + row[d])
                longest[target] = max(longest.get(target, 0), candidate)
        minimum.append(best)
        maximum.append({state: longest[component[state]] for state in graph})
    return PrefixBounds(tuple(minimum), tuple(maximum), graph, reverse, cyclic)
