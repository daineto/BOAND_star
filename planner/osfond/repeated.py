"""Exact repeated constrained scalar optimization for robust utility fronts."""
import time

from .search import QueryResult, _make_heuristic, _search, _validate_options


VERSION = 'repeated-constrained-v1'


def repeated_constrained_search(task, query, *, heuristic='blind', lookahead_depth=None,
                                max_expansions=None, timeout=None, checkpoint=None):
    """Enumerate the joint frontier by tightening a strict best-loss threshold.

    Each scalar solve minimizes (Lmax,Lmin,Cmax,Cmin), initially unconstrained,
    then subject to Lmin < the preceding solution's Lmin. A last infeasibility
    solve certifies coverage. Strict comparisons use exact losses, with no
    epsilon or integrality assumption. Every round restarts OPEN; grounding,
    task successor caches and heuristic caches are shared. Resource limits
    apply to the entire sequence, not individually to each scalar solve.
    """
    lookahead_depth, timeout = _validate_options(query, heuristic, lookahead_depth, max_expansions, timeout)
    if query.utilities != ('umin', 'umax'):
        raise ValueError('Repeated constrained enumeration requires both utility objectives')
    started = time.monotonic()
    answers, rounds = [], []
    counters = dict.fromkeys(('iterations', 'expansions', 'generations', 'pruned_budget',
                              'pruned_query', 'pruned_improper', 'max_open', 'pruned_constraint'), 0)
    threshold = None
    complete = False
    setup_seconds = heuristic_seconds = 0
    model, model_ready = None, False
    while True:
        remaining_time = None if timeout is None else timeout - (time.monotonic() - started)
        if remaining_time is not None and remaining_time <= 0:
            break
        remaining_expansions = (None if max_expansions is None else
                                max_expansions - counters['expansions'])
        initial_setup = 0
        if not model_ready:
            tick = time.perf_counter()
            model = _make_heuristic(task, heuristic, lookahead_depth,
                                    expired=lambda: timeout is not None and time.monotonic() - started >= timeout)
            initial_setup = time.perf_counter() - tick
            setup_seconds += initial_setup
            model_ready = True
            if model is not None and timeout is not None:
                remaining_time = timeout - (time.monotonic() - started)
                if remaining_time <= 0:
                    break
        result = _search(task, query, heuristic=heuristic, lookahead_depth=lookahead_depth,
                         timeout=remaining_time, max_expansions=remaining_expansions,
                         _first_solution=True, _loss_min_lt=threshold,
                         _model=model, _reuse_model=True)
        for key, value in result.counters.items():
            counters[key] = max(counters[key], value) if key == 'max_open' else counters[key] + value
        setup_seconds += result.heuristic_setup_seconds
        heuristic_seconds += result.heuristic_seconds
        solution = result.answers[0] if result.answers else None
        rounds.append({'loss_min_lt': None if threshold is None else str(threshold),
                       'status': ('incomplete' if not result.complete else
                                  'optimal' if solution is not None else 'infeasible'),
                       'complete': result.complete,
                       'elapsed_seconds': time.monotonic() - started,
                       'vector': None if solution is None else [str(v) for v in solution.evaluation.vector],
                       'counters': result.counters, 'seconds': result.seconds,
                       'heuristic_setup_seconds': result.heuristic_setup_seconds + initial_setup,
                       'bound_evaluation_seconds': result.heuristic_seconds,
                       'heuristic_cache': result.heuristic_cache})
        if not result.complete:
            break
        if solution is None:
            complete = True
            break
        answers.append(solution)
        threshold = solution.evaluation.loss_min
        if checkpoint is not None:
            checkpoint(QueryResult(list(answers), False, dict(counters),
                time.monotonic()-started, query, heuristic, setup_seconds,
                heuristic_seconds, lookahead_depth,
                {} if model is None else model.cache_statistics(),
                algorithm=VERSION, rounds=list(rounds)))
    counters['scalar_calls'] = len(rounds)
    return QueryResult(answers, complete, counters, time.monotonic() - started, query,
                       heuristic, setup_seconds, heuristic_seconds, lookahead_depth,
                       heuristic_cache={} if model is None else model.cache_statistics(),
                       algorithm=VERSION, rounds=rounds)
