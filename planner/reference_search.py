"""Unit-cost hard-goal references: deterministic A* and minimax policy search."""
from functools import lru_cache
import heapq
import itertools
import math
import time

from .costs import action_name
from .policy_metrics import prefix_bounds


VERSION = 'hard-goal-reference-v1'


def classical(task, *, expired=lambda: False, checkpoint=lambda result: None, max_expansions=None):
    started = time.monotonic()
    serial, queue = itertools.count(), []
    root = task.initial_state
    best = {root: 0}
    h = lru_cache(maxsize=65536)(task.evaluate)
    heapq.heappush(queue, (h(root), 0, next(serial), root, ()))
    expansions = generations = 0
    incumbent = None
    def result(complete, optimal=False):
        return dict(version=VERSION, mode='deterministic', complete=complete, optimal=optimal,
                    reference=incumbent, search_seconds=time.monotonic()-started,
                    counters=dict(expansions=expansions, generations=generations, states=len(best), open=len(queue)))
    if task.goal_reached(root):
        incumbent = dict(cost=0, plan=[])
        value = result(True, True); checkpoint(value); return value
    while queue:
        if expired() or (max_expansions is not None and expansions >= max_expansions):
            return result(False)
        f, g, _, state, path = heapq.heappop(queue)
        if best[state] != g:
            continue
        if incumbent is not None and f >= incumbent['cost']:
            return result(True, True)
        if f == math.inf:
            return result(True)
        if task.goal_reached(state):
            incumbent = dict(cost=g, plan=list(path))
            value = result(True, True); checkpoint(value); return value
        expansions += 1
        for op, child in task.get_successor_states(state):
            generations += 1
            ng = g+1
            if ng >= best.get(child, math.inf):
                continue
            best[child] = ng
            child_path=path+(op.name,)
            if task.goal_reached(child) and (incumbent is None or ng < incumbent['cost']):
                incumbent = dict(cost=ng, plan=list(child_path))
                checkpoint(result(False))
            heapq.heappush(queue, (ng+h(child), ng, next(serial), child, child_path))
    return result(True, incumbent is not None)


def minimax(task, *, expired=lambda: False, checkpoint=lambda result: None, max_expansions=None):
    """Best-first partial stationary policies, ordered by exact MaxSum bounds.

    All positive cycles are excluded. On a closed acyclic policy every leaf is
    a hard goal and its maximum prefix is its exact worst execution cost.
    """
    started = time.monotonic()
    serial, queue = itertools.count(), []
    expansions = generations = pruned_cycles = pruned_dead = max_open = 0
    incumbent = None
    h = lru_cache(maxsize=65536)(task.evaluate)
    @lru_cache(maxsize=65536)
    def actions(state):
        grouped = {}
        for op, child in task.get_successor_states(state):
            grouped.setdefault(action_name(op.name), []).append(child)
        return tuple((name, tuple(dict.fromkeys(children))) for name, children in grouped.items())
    def evaluate(strategy):
        nonlocal pruned_cycles, pruned_dead
        graph, weights, pending, goals = {}, {}, set(), set()
        seen, todo = {task.initial_state}, [task.initial_state]
        for state in todo:
            if task.goal_reached(state):
                goals.add(state); continue
            action = strategy.get(state)
            if action is None:
                pending.add(state); continue
            graph[state] = action[1]; weights[state] = (1,)
            for child in action[1]:
                if child not in seen:
                    seen.add(child); todo.append(child)
        prefixes = prefix_bounds(task.initial_state, graph, weights, dimensions=1)
        if prefixes.cyclic:
            pruned_cycles += 1; return None
        estimates = [prefixes.maximum[0][s]+(0 if s in goals else h(s)) for s in pending | goals]
        bound = max(estimates, default=math.inf)
        if bound == math.inf:
            pruned_dead += 1; return None
        return bound, pending
    def result(complete, optimal=False):
        return dict(version=VERSION, mode='robust', complete=complete, optimal=optimal,
                    reference=incumbent, search_seconds=time.monotonic()-started,
                    counters=dict(expansions=expansions, generations=generations, open=len(queue),
                                  max_open=max_open, pruned_cycles=pruned_cycles, pruned_dead=pruned_dead))
    def save(strategy, cost):
        return dict(cost=cost, policy=[dict(state=sorted(s), action=a[0])
                                      for s,a in sorted(strategy.items(),key=lambda p:tuple(sorted(p[0])))])
    initial = evaluate({})
    if initial is None:
        return result(True)
    if not initial[1]:
        incumbent=save({},0)
        value=result(True,True);checkpoint(value);return value
    heapq.heappush(queue, (initial[0], 0, next(serial), {}, initial[1]))
    max_open = 1
    while queue:
        if expired() or (max_expansions is not None and expansions >= max_expansions):
            return result(False)
        f, _, _, strategy, pending = heapq.heappop(queue)
        if incumbent is not None and f >= incumbent['cost']:
            return result(True, True)
        if not pending:
            incumbent = save(strategy,f)
            value = result(True, True); checkpoint(value); return value
        expansions += 1
        state = min(pending,key=lambda s:tuple(sorted(s)))
        for action in actions(state):
            if expired():
                return result(False)
            generations += 1
            child = dict(strategy); child[state] = action
            evaluated = evaluate(child)
            if evaluated is None:
                continue
            bound, remaining = evaluated
            if not remaining and (incumbent is None or bound < incumbent['cost']):
                incumbent = save(child,bound)
                checkpoint(result(False))
            if incumbent is None or bound < incumbent['cost']:
                heapq.heappush(queue, (bound,-len(child),next(serial),child,remaining))
        max_open = max(max_open,len(queue))
    return result(True,incumbent is not None)
