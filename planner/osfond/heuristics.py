"""Katz–Keyder bound-sensitive hmax on a delete-relaxed compiled task.

Primary cost is loss, secondary cost is execution. This is the published
budget-filtered-achiever recurrence, not a utility-conditioned Cmax estimate.
See docs/osfond-grounded.md for the relaxation and policy-bound justification.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
from typing import NamedTuple

from planner.costs import action_name, nonnegative_cost
from .task import AccountingState


HEURISTIC_VERSIONS = {'blind': 'blind-v1', 'hmax': 'katz-keyder-hmax-v1',
                      'utility-sum': 'independent-utility-sum-v1',
                      'andor': 'andor-utility-loss-v1',
                      'andor-adaptive': 'adaptive-andor-utility-loss-v1'}


class LossBounds(NamedTuple):
    """Suffix lower bounds in the order (worst loss, best loss)."""
    worst: object
    best: object


class LookaheadTimeout(Exception):
    """Cooperative search deadline reached between lookahead nodes."""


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

    def estimate(self, state, budget):
        value = self.evaluate(state, budget)
        return LossBounds(value, value)

    def cache_statistics(self):
        return {'state_budget': self.evaluate.cache_info()._asdict()}


class IndependentUtilityBounds:
    """Sum distinct terminal-loss bounds, not action-achievement distances.

    Each variable's independently reachable maximum utility upper-bounds its
    value on every real budget-feasible trajectory. The sum of the resulting
    loss lower bounds is valid for both best and worst terminal loss.
    """
    version = HEURISTIC_VERSIONS['utility-sum']

    def __init__(self, task, maxsize=65536):
        self.task = task
        self.relaxation = BoundSensitiveHMax(task, maxsize=maxsize)
        self.evaluate = lru_cache(maxsize=maxsize)(self._evaluate)

    def _evaluate(self, state, budget):
        budget = nonnegative_cost(budget)
        if isinstance(state, AccountingState):
            return sum(v.maximum - v.value(state.original).utility
                       for v in self.task.variables[state.index:])
        self.task.utility(state)
        secondary = hmax_facts(self.relaxation.actions,
                               self.relaxation.facts(state), 'execution')
        total = 0
        for variable in self.task.variables:
            utilities = []
            for value in variable.values:
                literals = ({self.relaxation.literal(f, True) for f in value.requires} |
                            {self.relaxation.literal(f, False) for f in value.forbids})
                distance = max((secondary.get(f, math.inf) for f in literals), default=0)
                if distance <= budget:
                    utilities.append(value.utility)
            # The current value is reachable at zero cost: stop is available.
            total += variable.maximum - max(utilities)
        return total

    def estimate(self, state, budget):
        value = self.evaluate(state, budget)
        return LossBounds(value, value)

    def cache_statistics(self):
        return {'state_budget': self.evaluate.cache_info()._asdict()}


class AndOrUtilityBounds:
    """Budgeted outcome-aware loss backups with independent-utility cutoffs.

    Worst loss minimizes over actions and maximizes over outcomes; best loss
    minimizes over both. Every affordable action and outcome is represented.
    History-dependent choices relax stationary policies. Cache entries are
    task-local and keyed by state, exact budget and remaining depth.
    """
    version = HEURISTIC_VERSIONS['andor']

    def __init__(self, task, depth=2, maxsize=65536, expired=None):
        if type(depth) is not int or depth < 0:
            raise ValueError('Lookahead depth must be a nonnegative integer')
        self.task, self.depth, self.expired = task, depth, expired
        self.cutoff = IndependentUtilityBounds(task, maxsize=maxsize)
        self.lookahead = lru_cache(maxsize=maxsize)(self._lookahead)

    def _lookahead(self, state, budget, depth):
        if self.expired is not None and self.expired():
            raise LookaheadTimeout()
        budget = nonnegative_cost(budget)
        if type(depth) is not int or depth < 0:
            raise ValueError('Lookahead depth must be a nonnegative integer')
        base = self.cutoff.evaluate(state, budget)
        if depth == 0 or isinstance(state, AccountingState):
            return LossBounds(base, base)
        worst = best = self.task.maximum_utility - self.task.utility(state)
        for action in self.task.actions(state):
            if self.expired is not None and self.expired():
                raise LookaheadTimeout()
            if action.kind != 'original' or action.execution > budget:
                continue
            children = [self.lookahead(child, budget - action.execution, depth - 1)
                        for child in action.successors]
            worst = min(worst, max(pair.worst for pair in children))
            best = min(best, min(pair.best for pair in children))
        # Retain both admissible constituents, without assuming consistency.
        return LossBounds(max(base, worst), max(base, best))

    def estimate(self, state, budget):
        return self.lookahead(state, budget, self.depth)

    def cache_statistics(self):
        return {'cutoff_state_budget': self.cutoff.evaluate.cache_info()._asdict(),
                'lookahead_state_budget_depth': self.lookahead.cache_info()._asdict()}


def lookahead_configuration(heuristic, depth=None):
    """Versioned selected AND/OR rule; depth is a cap for adaptive guidance."""
    if heuristic == 'andor-adaptive':
        if depth is not None and (type(depth) is not int or depth != 6):
            raise ValueError('Selected adaptive rule requires maximum depth 6')
        return {'mode':'adaptive','max_depth':6,'node_quota':256,
                'rule_version':'completed-depth-selection-v1'}
    if heuristic == 'andor':
        depth = 2 if depth is None else depth
        if type(depth) is not int or depth < 0:
            raise ValueError('Lookahead depth must be a nonnegative integer')
        return {'mode':'fixed','depth':depth}
    if depth is not None:
        raise ValueError('lookahead_depth is only supported with AND/OR guidance')
    return None
