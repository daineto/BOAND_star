"""Query-specific stationary-policy search for finite robust OS/FOND budgets."""
from dataclasses import dataclass
import heapq
import itertools
import math
import time

from planner.costs import nonnegative_cost
from .evaluation import evaluate_policy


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


def policy_bounds(evaluation, query, estimate_loss=None):
    """Admissible and goal-aware four-dimensional bounds for robust queries.

    Every suffix at a shared state must fit B minus its *worst* prefix, since
    stationary continuations are available after every incoming history.
    This conditions only the loss estimate; execution bounds stay unconditional.
    """
    if estimate_loss is None or evaluation.c_max > query.budget:
        return evaluation.vector
    low, high = [], []
    for state in evaluation.pending | evaluation.goals:
        h = (0 if state in evaluation.goals else
             estimate_loss(state, query.budget - evaluation.prefixes.maximum[0][state]))
        if h == math.inf:
            return evaluation.c_min, evaluation.c_max, math.inf, math.inf
        low.append(evaluation.prefixes.minimum[1][state] + h)
        high.append(evaluation.prefixes.maximum[1][state] + h)
    return evaluation.c_min, evaluation.c_max, max(high, default=math.inf), min(low, default=math.inf)


def weakly_dominates(left, right):
    return all(x <= y for x, y in zip(left, right))


def search(task, query, *, heuristic='blind', max_expansions=None, timeout=None):
    """Return query coverage representatives only if complete is true.

    Stop assigns the entire unique bookkeeping suffix without searching its
    deterministic steps. The compiled evaluation still includes all suffix
    edges. Bounds are recomputed exactly for every extension. No accumulated
    cost is put into logical state and no history-dependent decisions are made.
    """
    if not isinstance(query, RobustQuery):
        raise ValueError('Expected RobustQuery')
    if heuristic not in ('blind', 'hmax'):
        raise ValueError('Guidance must be blind or hmax (Katz–Keyder)')
    if max_expansions is not None and (type(max_expansions) is not int or max_expansions < 0):
        raise ValueError('max_expansions must be a nonnegative integer')
    if timeout is not None:
        timeout = nonnegative_cost(timeout)
    started = time.monotonic()
    setup_started = time.perf_counter()
    estimate = None
    heuristic_seconds = 0
    if heuristic == 'hmax':
        from .heuristics import BoundSensitiveHMax
        estimate = BoundSensitiveHMax(task).evaluate
    setup_seconds = time.perf_counter() - setup_started
    def bounds_for(evaluation):
        nonlocal heuristic_seconds
        tick = time.perf_counter()
        vector = policy_bounds(evaluation, query, estimate)
        heuristic_seconds += time.perf_counter() - tick
        return vector
    serial, queue, answers = itertools.count(), [], []
    counters = dict.fromkeys(('iterations', 'expansions', 'generations', 'pruned_budget',
                              'pruned_query', 'pruned_improper', 'max_open'), 0)
    root = evaluate_policy(task, {})
    root_vector = bounds_for(root)
    heapq.heappush(queue, (query.key(root_vector), next(serial), {}, root, root_vector))
    counters['max_open'] = 1
    complete = True
    while queue:
        if timeout is not None and time.monotonic() - started >= timeout:
            complete = False
            break
        _, _, strategy, evaluation, vector = heapq.heappop(queue)
        counters['iterations'] += 1
        if evaluation.c_max > query.budget:
            counters['pruned_budget'] += 1
            continue
        if any(weakly_dominates(query.objectives(answer.evaluation.vector),
                               query.objectives(vector)) for answer in answers):
            counters['pruned_query'] += 1
            continue
        if evaluation.closed:
            if evaluation.proper:
                answers.append(Solution(strategy, evaluation))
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
            heapq.heappush(queue, (query.key(vector), next(serial), child, bounds, vector))
        counters['max_open'] = max(counters['max_open'], len(queue))
    return QueryResult(answers, complete, counters, time.monotonic() - started, query,
                       heuristic, setup_seconds, heuristic_seconds)
