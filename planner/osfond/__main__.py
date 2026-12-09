"""Run one bounded OS/FOND query on the explicitly supported PDDL subset."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import resource
import time

from analysis.osfond_replay import replay_policy
from .parsing import load_pddl_task
from .evaluation import project_policy
from .search import RobustQuery, search
from .heuristics import HEURISTIC_VERSIONS, lookahead_configuration
from .repeated import repeated_constrained_search


def result_record(task, result, preprocessing_seconds):
    answers = []
    for answer in result.answers:
        e = answer.evaluation
        policy = project_policy(answer.strategy)
        actual = replay_policy(task, policy)
        if actual != (e.c_min, e.c_max, e.u_min, e.u_max) or actual[1] > result.query.budget:
            raise ValueError('Independent original-policy replay disagrees with search')
        answers.append({'c_min': str(e.c_min), 'c_max': str(e.c_max),
                        'u_min': str(e.u_min), 'u_max': str(e.u_max),
                        'loss_min': str(e.loss_min), 'loss_max': str(e.loss_max),
                        'policy': [{'state': sorted(state), 'action': name}
                                   for state, name in sorted(policy.items(), key=lambda p: tuple(sorted(p[0])))],
                        'replayed': True})
    return {'schema_version': 1, 'compilation': task.compilation_version,
            'query_version': result.query.version,
            'algorithm': result.algorithm, 'rounds': result.rounds,
            'heuristic': HEURISTIC_VERSIONS[result.heuristic],
            'loss_bounds_version': 'separate-suffix-loss-v1',
            'lookahead_depth': result.lookahead_depth,
            'lookahead_configuration': lookahead_configuration(result.heuristic,result.lookahead_depth),
            'heuristic_cache': result.heuristic_cache,
            'input': getattr(task, 'input_provenance', {'adapter': 'programmatic'}),
            'budget': str(result.query.budget), 'budget_semantics': 'cmax',
            'utilities': result.query.utilities, 'maximum_utility': str(task.maximum_utility),
            'complete': result.complete, 'answers': answers, 'counters': result.counters,
            'timings': {'parsing_compilation_grounding_seconds': preprocessing_seconds,
                        'search_including_heuristic_seconds': result.seconds,
                        'heuristic_setup_seconds': result.heuristic_setup_seconds,
                        'bound_evaluation_seconds': result.heuristic_seconds}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain', type=Path)
    parser.add_argument('problem', type=Path)
    parser.add_argument('--budget', type=Fraction, help='Override the PDDL :bound exactly')
    parser.add_argument('--utilities', choices=('umin', 'umax', 'both'), default='both')
    parser.add_argument('--heuristic', choices=tuple(HEURISTIC_VERSIONS), default='blind')
    parser.add_argument('--algorithm', choices=('joint', 'repeated'), default='joint',
                        help='Joint search or exact repeated constrained scalar solves')
    parser.add_argument('--lookahead-depth', type=int,
                        help='Fixed AND/OR depth (default 2), or adaptive cap (selected rule requires 6)')
    parser.add_argument('--grounder', choices=('pyperplan', 'downward-direct'), default='pyperplan')
    parser.add_argument('--max-expansions', type=int)
    parser.add_argument('--timeout', type=float, default=30, help='Search deadline in seconds, excluding preprocessing')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error('Output already exists; choose a fresh path')
    cap = 6_000_000 * 1024
    _, hard = resource.getrlimit(resource.RLIMIT_AS)
    if hard != resource.RLIM_INFINITY:
        cap = min(cap, hard)
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    started = time.perf_counter()
    try:
        task, bound = load_pddl_task(args.domain, args.problem, backend=args.grounder)
        budget = args.budget if args.budget is not None else bound
        if budget is None:
            raise ValueError('Provide :bound or --budget')
        query = RobustQuery(budget, ('umin', 'umax') if args.utilities == 'both' else (args.utilities,))
        preprocessing = time.perf_counter() - started
        solve = search if args.algorithm == 'joint' else repeated_constrained_search
        result = solve(task, query, heuristic=args.heuristic, lookahead_depth=args.lookahead_depth,
                       max_expansions=args.max_expansions, timeout=args.timeout)
        record = result_record(task, result, preprocessing)
    except ValueError as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        stream.write(json.dumps(record, indent=2, allow_nan=False) + '\n')
    print(f'{"Complete" if result.complete else "Incomplete"}: {len(result.answers)} answers; {args.output}')
    return 0 if result.complete else 2


if __name__ == '__main__':
    raise SystemExit(main())
