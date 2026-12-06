"""Query-specific stationary-policy search for finite robust OS/FOND budgets."""
from dataclasses import dataclass, field
import heapq
import itertools
import math
import time

from planner.costs import nonnegative_cost
from .evaluation import evaluate_policy
from .heuristics import (HEURISTIC_VERSIONS, AndOrUtilityBounds, BoundSensitiveHMax,
                         IndependentUtilityBounds, LookaheadTimeout, LossBounds)


@dataclass(frozen=True)
class RobustQuery:
    budget: object
    utilities: tuple = ('umin', 'umax')
    cost: str = 'cmax'
    version = 'robust-utility-v1'

    def __post_init__(self):
        object.__setattr__(self, 'budget', nonnegative_cost(self.budget))
        object.__setattr__(self, 'utilities', tuple(self.utilities))
        if self.cost != 'cmax':
            raise ValueError('Only finite robust Cmax budgets are supported')
        if self.utilities not in (('umin',), ('umax',), ('umin', 'umax')):
            raise ValueError('Utilities must be umin, umax, or (umin, umax)')

    @property
    def dimensions(self):
        return tuple({'umin': 2, 'umax': 3}[u] for u in self.utilities)

    @property
    def order(self):
        selected = self.dimensions + (1,)
        return selected + tuple(d for d in range(4) if d not in selected)

    def key(self, vector):
        return tuple(vector[d] for d in self.order)

    def objectives(self, vector):
        return tuple(vector[d] for d in self.dimensions)


@dataclass
class Solution:
    strategy: dict
    evaluation: object


@dataclass
class QueryResult:
    answers: list
    complete: bool
    counters: dict
    seconds: float
    query: RobustQuery
    heuristic: str
    heuristic_setup_seconds: float = 0
    heuristic_seconds: float = 0
    lookahead_depth: object = None
    heuristic_cache: dict = field(default_factory=dict)
    algorithm: str = 'joint-frontier-v1'
    rounds: list = field(default_factory=list)


def policy_bounds(evaluation, query, estimate_losses=None):
    """Admissible and goal-aware four-dimensional bounds for robust queries.

    Every suffix at a shared state must fit B minus its *worst* prefix, since
    stationary continuations are available after every incoming history.
    This conditions only the loss estimate; execution bounds stay unconditional.
    The callback returns (worst-loss, best-loss) lower bounds. MaxSum uses the
    former, MinSum the latter; a worst-loss bound need not bound each trajectory.
    """
    if estimate_losses is None or evaluation.c_max > query.budget:
        return evaluation.vector
    low, high = [], []
    for state in evaluation.pending | evaluation.goals:
        worst, best = (LossBounds(0, 0) if state in evaluation.goals else
                       estimate_losses(state, query.budget - evaluation.prefixes.maximum[0][state]))
        low.append(evaluation.prefixes.minimum[1][state] + best)
        high.append(evaluation.prefixes.maximum[1][state] + worst)
    return evaluation.c_min, evaluation.c_max, max(high, default=math.inf), min(low, default=math.inf)


def weakly_dominates(left, right):
    return all(x <= y for x, y in zip(left, right))


def _validate_options(query, heuristic, lookahead_depth, max_expansions, timeout):
    if not isinstance(query, RobustQuery):
        raise ValueError('Expected RobustQuery')
    if heuristic not in HEURISTIC_VERSIONS:
        raise ValueError('Guidance must be blind, hmax, utility-sum or andor')
    if heuristic == 'andor':
        lookahead_depth = 2 if lookahead_depth is None else lookahead_depth
        if type(lookahead_depth) is not int or lookahead_depth < 0:
            raise ValueError('Lookahead depth must be a nonnegative integer')
    elif lookahead_depth is not None:
        raise ValueError('lookahead_depth is only supported with andor guidance')
    if max_expansions is not None and (type(max_expansions) is not int or max_expansions < 0):
        raise ValueError('max_expansions must be a nonnegative integer')
    if timeout is not None:
        timeout = nonnegative_cost(timeout)
    return lookahead_depth, timeout


def search(task, query, *, heuristic='blind', lookahead_depth=None,
           max_expansions=None, timeout=None, checkpoint=None):
    """Return query coverage representatives only if complete is true.

    Stop assigns the entire unique bookkeeping suffix without searching its
    deterministic steps. Bounds are recomputed exactly for every extension.
    Logical states and stationary decisions are independent of accumulated cost.
    """
    return _search(task, query, heuristic=heuristic, lookahead_depth=lookahead_depth,
                   max_expansions=max_expansions, timeout=timeout, checkpoint=checkpoint)


def _make_heuristic(task, heuristic, lookahead_depth, expired):
    if heuristic == 'hmax':
        return BoundSensitiveHMax(task)
    if heuristic == 'utility-sum':
        return IndependentUtilityBounds(task)
    if heuristic == 'andor':
        return AndOrUtilityBounds(task, lookahead_depth, expired=expired)
    return None


def _search(task, query, *, heuristic='blind', lookahead_depth=None,
            max_expansions=None, timeout=None, _first_solution=False, _loss_min_lt=None,
            _model=None, _reuse_model=False, checkpoint=None):
    """Shared engine; first-solution mode certifies a constrained scalar optimum.

    The private mode uses the joint lexicographic order, a strict best-loss
    constraint, and stops at the first proper solution removed from OPEN.
    Its complete flag certifies that scalar subproblem, not an entire frontier.
    """
    lookahead_depth, timeout = _validate_options(query, heuristic, lookahead_depth, max_expansions, timeout)
    if _loss_min_lt is not None:
        _loss_min_lt = nonnegative_cost(_loss_min_lt)
    started = time.monotonic()
    setup_started = time.perf_counter()
    heuristic_seconds = 0
    model = (_model if _reuse_model else
             _make_heuristic(task, heuristic, lookahead_depth,
                             expired=lambda: timeout is not None and time.monotonic() - started >= timeout))
    setup_seconds = time.perf_counter() - setup_started
    def bounds_for(evaluation):
        nonlocal heuristic_seconds
        tick = time.perf_counter()
        try:
            return policy_bounds(evaluation, query, None if model is None else model.estimate)
        finally:
            heuristic_seconds += time.perf_counter() - tick
    serial, queue, answers = itertools.count(), [], []
    counters = dict.fromkeys(('iterations', 'expansions', 'generations', 'pruned_budget',
                              'pruned_query', 'pruned_improper', 'max_open'), 0)
    if _first_solution:
        counters['pruned_constraint'] = 0
    complete = True
    try:
        root = evaluate_policy(task, {})
        root_vector = bounds_for(root)
        heapq.heappush(queue, (query.key(root_vector), next(serial), {}, root, root_vector))
        counters['max_open'] = 1
        while queue:
            if timeout is not None and time.monotonic() - started >= timeout:
                complete = False
                break
            _, _, strategy, evaluation, vector = heapq.heappop(queue)
            counters['iterations'] += 1
            if evaluation.c_max > query.budget:
                counters['pruned_budget'] += 1
                continue
            if _loss_min_lt is not None and vector[3] >= _loss_min_lt:
                counters['pruned_constraint'] += 1
                continue
            if any(weakly_dominates(query.objectives(answer.evaluation.vector),
                                   query.objectives(vector)) for answer in answers):
                counters['pruned_query'] += 1
                continue
            if evaluation.closed:
                if evaluation.proper:
                    answers.append(Solution(strategy, evaluation))
                    if _first_solution:
                        break
                    if checkpoint is not None:
                        checkpoint(QueryResult(list(answers), False, dict(counters),
                            time.monotonic()-started, query, heuristic, setup_seconds,
                            heuristic_seconds, lookahead_depth,
                            {} if model is None else model.cache_statistics()))
                else:
                    counters['pruned_improper'] += 1
                continue
            if max_expansions is not None and counters['expansions'] >= max_expansions:
                complete = False
                break
            counters['expansions'] += 1
            # Terminal suffixes are assigned immediately; pending states are original.
            state = min(evaluation.pending, key=lambda value: tuple(sorted(value)))
            for action in task.actions(state):
                counters['generations'] += 1
                if action.kind == 'stop':
                    child = task.terminal_extension(strategy, state)
                else:
                    child = dict(strategy)
                    child[state] = action
                bounds = evaluate_policy(task, child)
                if bounds.c_max > query.budget:
                    counters['pruned_budget'] += 1
                    continue
                vector = bounds_for(bounds)
                if _loss_min_lt is not None and vector[3] >= _loss_min_lt:
                    counters['pruned_constraint'] += 1
                    continue
                heapq.heappush(queue, (query.key(vector), next(serial), child, bounds, vector))
            counters['max_open'] = max(counters['max_open'], len(queue))
    except LookaheadTimeout:
        complete = False
    return QueryResult(answers, complete, counters, time.monotonic() - started, query,
                       heuristic, setup_seconds, heuristic_seconds, lookahead_depth,
                       {} if model is None else model.cache_statistics(),
                       algorithm='constrained-scalar-v1' if _first_solution else 'joint-frontier-v1')
