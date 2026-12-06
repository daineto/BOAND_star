"""Independent Python transition and NetworkX DAG checks for reference outputs."""
import networkx as nx
from planner.costs import action_name


def replay(task, result):
    reference = result.get('reference')
    if reference is None:
        return None
    if result['mode'] == 'deterministic':
        state = task.initial_state
        for name in reference['plan']:
            options = [child for op,child in task.get_successor_states(state) if op.name==name]
            if len(options)!=1:
                raise ValueError('Invalid deterministic reference action')
            state=options[0]
        if not task.goal_reached(state) or len(reference['plan'])!=reference['cost']:
            raise ValueError('Deterministic reference fails hard goals or cost')
        return reference['cost']
    policy = {}
    for row in reference['policy']:
        state=frozenset(row['state'])
        if state in policy:
            raise ValueError('Duplicate policy state')
        policy[state]=row['action']
    root=task.initial_state
    graph=nx.DiGraph(); graph.add_node(root)
    seen,todo,goals={root},[root],set()
    for state in todo:
        if task.goal_reached(state):
            goals.add(state); continue
        if state not in policy:
            raise ValueError('Reference policy has a non-goal leaf')
        children=[child for op,child in task.get_successor_states(state)
                  if action_name(op.name)==policy[state]]
        if not children:
            raise ValueError('Inapplicable reference policy action')
        for child in children:
            graph.add_edge(state,child)
            if child not in seen:
                seen.add(child);todo.append(child)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError('Reference policy is cyclic')
    lengths={root:0}
    for state in nx.topological_sort(graph):
        for child in graph[state]:
            lengths[child]=max(lengths.get(child,0),lengths[state]+1)
    cost=max(lengths[g] for g in goals)
    if cost!=reference['cost']:
        raise ValueError('Reference worst cost disagrees with DAG longest path')
    return cost
