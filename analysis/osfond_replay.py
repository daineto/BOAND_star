"""Independent original-task replay, without compiled costs or policy bounds."""
import networkx as nx

from planner.costs import action_name


def replay_policy(task, strategy):
    original = task.original
    graph = nx.DiGraph()
    root = original.initial_state
    graph.add_node(root)
    seen, pending, terminals = {root}, [root], set()
    for state in pending:
        if state not in strategy:
            terminals.add(state)
            continue
        name = strategy[state]
        successors = [child for op, child in original.get_successor_states(state)
                      if action_name(op.name) == name]
        if not successors:
            raise ValueError(f'Inapplicable original policy action: {name}')
        for child in successors:
            graph.add_edge(state, child, weight=original.execution_cost(name))
            if child not in seen:
                seen.add(child); pending.append(child)
    good = set(terminals)
    for terminal in terminals:
        good.update(nx.ancestors(graph, terminal))
    if good != seen:
        raise ValueError('Original policy cannot terminate from every reachable state')
    best = nx.single_source_dijkstra_path_length(graph, root)
    if nx.is_directed_acyclic_graph(graph):
        longest = {root: 0}
        for state in nx.topological_sort(graph):
            for child in graph[state]:
                candidate = longest[state] + graph[state][child]['weight']
                longest[child] = max(longest.get(child, 0), candidate)
        worst = max(longest[state] for state in terminals)
    else:
        worst = float('inf')
    return (min(best[state] for state in terminals), worst,
            min(task.utility(state) for state in terminals),
            max(task.utility(state) for state in terminals))
