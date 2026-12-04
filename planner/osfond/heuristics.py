"""Katz–Keyder bound-sensitive hmax on a delete-relaxed compiled task.

Primary cost is loss, secondary cost is execution. This is the published
budget-filtered-achiever recurrence, not a utility-conditioned Cmax estimate.
See docs/osfond-grounded.md for the relaxation and policy-bound justification.
"""
from dataclasses import dataclass
from functools import lru_cache
import math

from planner.costs import action_name, nonnegative_cost
from .task import AccountingState


@dataclass(frozen=True)
class RelaxedAction:
    preconditions: frozenset
    effects: frozenset
    execution: object
    loss: object

    def __post_init__(self):
        object.__setattr__(self, 'preconditions', frozenset(self.preconditions))
        object.__setattr__(self, 'effects', frozenset(self.effects))
        object.__setattr__(self, 'execution', nonnegative_cost(self.execution))
        object.__setattr__(self, 'loss', nonnegative_cost(self.loss))


def hmax_facts(actions, initial, measure):
    """Least relaxed costs, with max over preconditions and min over achievers."""
    values = dict.fromkeys(initial, 0)
    changed = True
    while changed:
        changed = False
        for action in actions:
            pre = max((values.get(fact, math.inf) for fact in action.preconditions), default=0)
            if pre == math.inf:
                continue
            candidate = pre + getattr(action, measure)
            for fact in action.effects:
                if candidate < values.get(fact, math.inf):
                    values[fact] = candidate
                    changed = True
    return values


def bound_sensitive_hmax(actions, initial, goals, budget):
    """Published single-secondary-bound recurrence, including achiever cost."""
    budget = nonnegative_cost(budget)
    actions = tuple(actions)
    secondary = hmax_facts(actions, initial, 'execution')
    permitted = []
    for action in actions:
        pre = max((secondary.get(fact, math.inf) for fact in action.preconditions), default=0)
        if pre != math.inf and pre + action.execution <= budget:
            permitted.append(action)
    primary = hmax_facts(permitted, initial, 'loss')
    return max((primary.get(goal, math.inf) for goal in goals), default=0)


class BoundSensitiveHMax:
    """All-outcome, dual-rail relaxation of canonical terminal compilation.

    Bookkeeping order is relaxed: each variable has an independent goal. This
    preserves the published SG hmax aggregation rather than introducing an
    additive loss chain into the estimate. Real search still uses canonical
    suffixes. Each cache key includes the state and remaining robust budget.
    """
    version = 'katz-keyder-hmax-v1'
    run = ('phase', 'original')
    accounting = ('phase', 'accounting')

    def __init__(self, task, maxsize=65536):
        self.task = task
        universe = set(task.original.facts) | set(task.initial_state)
        for op in task.original.operators:
            universe.update(op.preconditions | op.add_effects | op.del_effects)
        for variable in task.variables:
            for value in variable.values:
                universe.update(value.requires | value.forbids)
        self.universe = frozenset(universe)
        actions = []
        for op in task.original.operators:
            pre = {self.run} | {self.literal(fact, True) for fact in op.preconditions}
            effects = ({self.literal(fact, True) for fact in op.add_effects} |
                       {self.literal(fact, False) for fact in op.del_effects - op.add_effects})
            actions.append(RelaxedAction(pre, effects,
                                         task.original.execution_cost(action_name(op.name)), 0))
        actions.append(RelaxedAction({self.run}, {self.accounting}, 0, 0))
        goals = set()
        for i, variable in enumerate(task.variables):
            goal = ('accounted', i)
            goals.add(goal)
            for value in variable.values:
                pre = ({self.accounting} |
                       {self.literal(fact, True) for fact in value.requires} |
                       {self.literal(fact, False) for fact in value.forbids})
                actions.append(RelaxedAction(pre, {goal}, 0, variable.maximum - value.utility))
        self.actions = tuple(actions)
        self.goals = frozenset(goals or {self.accounting})
        self.evaluate = lru_cache(maxsize=maxsize)(self._evaluate)

    @staticmethod
    def literal(fact, positive):
        return 'fact', fact, positive

    def facts(self, state):
        original = state.original if isinstance(state, AccountingState) else state
        facts = {self.literal(fact, fact in original) for fact in self.universe}
        if isinstance(state, AccountingState):
            facts.add(self.accounting)
            facts.update(('accounted', i) for i in range(state.index))
        else:
            facts.add(self.run)
        return frozenset(facts)

    def _evaluate(self, state, budget):
        return bound_sensitive_hmax(self.actions, self.facts(state), self.goals, budget)
