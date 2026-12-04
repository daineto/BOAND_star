"""Evaluate compiled policies with exact execution/loss bounds and properness."""
from dataclasses import dataclass
import math

from planner.policy_metrics import prefix_bounds


@dataclass
class PolicyEvaluation:
    prefixes: object
    pending: frozenset
    goals: frozenset
    closed: bool
    proper: bool
    c_min: object
    c_max: object
    loss_min: object
    loss_max: object
    u_min: object
    u_max: object

    @property
    def vector(self):
        """All-minimization order: Cmin, Cmax, Lmax, Lmin."""
        return self.c_min, self.c_max, self.loss_max, self.loss_min


def evaluate_policy(task, strategy):
    graph, costs, goals, pending = {}, {}, set(), set()
    seen, frontier = {task.initial_state}, [task.initial_state]
    for state in frontier:
        if task.goal_reached(state):
            goals.add(state)
            continue
        action = strategy.get(state)
        if action is None:
            pending.add(state)
            continue
        if action not in task.actions(state):
            raise ValueError('Inapplicable or altered compiled policy action')
        graph[state] = action.successors
        costs[state] = action.costs
        for child in action.successors:
            if child not in seen:
                seen.add(child)
                frontier.append(child)
    bounds = prefix_bounds(task.initial_state, graph, costs)
    good, frontier = set(goals), list(goals)
    for state in frontier:
        for parent in bounds.predecessors[state]:
            if parent not in good:
                good.add(parent)
                frontier.append(parent)
    closed, proper = not pending, seen <= good
    leaves = pending | goals
    c_min = min((bounds.minimum[0][state] for state in leaves), default=math.inf)
    # Prefix maximum also detects reachable positive cycles with no exit.
    c_max = max(bounds.maximum[0].values())
    loss_min = min((bounds.minimum[1][state] for state in leaves), default=math.inf)
    loss_max = max((bounds.maximum[1][state] for state in leaves), default=math.inf)
    return PolicyEvaluation(bounds, frozenset(pending), frozenset(goals), closed, proper,
                            c_min, c_max, loss_min, loss_max,
                            -math.inf if loss_max == math.inf else task.maximum_utility - loss_max,
                            -math.inf if loss_min == math.inf else task.maximum_utility - loss_min)


def project_policy(strategy):
    """Remove stop/accounting assignments to obtain the original partial policy."""
    return {state: action.name for state, action in strategy.items() if action.kind == 'original'}
