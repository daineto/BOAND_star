"""Exact validation for OS/FOND JSON artifacts; no historical unit sentinel."""
from fractions import Fraction

from .osfond_replay import replay_policy
from planner.osfond.heuristics import HEURISTIC_VERSIONS


FIELDS = ('c_min', 'c_max', 'u_min', 'u_max')


def check_record(record, expected, task, configuration, entry):
    if record.get('schema_version') != 1 or record.get('query_version') != 'robust-utility-v1':
        raise ValueError('Unsupported OS/FOND result version')
    if record.get('compilation') != 'canonical-terminal-v1' or record.get('budget_semantics') != 'cmax':
        raise ValueError('Wrong compilation or budget semantics')
    if record.get('complete') is not True:
        raise ValueError('Incomplete query does not establish coverage')
    algorithm = getattr(configuration, 'algorithm', 'joint')
    wanted_algorithm = {'joint': 'joint-frontier-v1', 'repeated': 'repeated-constrained-v1'}[algorithm]
    if record.get('algorithm', 'joint-frontier-v1') != wanted_algorithm:
        raise ValueError('Result algorithm mismatch')
    mode = configuration.utilities
    wanted_utilities = ['umin', 'umax'] if mode == 'both' else [mode]
    wanted_heuristic = HEURISTIC_VERSIONS[configuration.heuristic]
    if record.get('utilities') != wanted_utilities or record.get('heuristic') != wanted_heuristic:
        raise ValueError('Result configuration mismatch')
    if configuration.heuristic in ('utility-sum', 'andor'):
        if record.get('loss_bounds_version') != 'separate-suffix-loss-v1':
            raise ValueError('Unsupported suffix-loss interface')
        depth = ((2 if configuration.lookahead_depth is None else configuration.lookahead_depth)
                 if configuration.heuristic == 'andor' else None)
        if record.get('lookahead_depth') != depth:
            raise ValueError('Result lookahead depth mismatch')
    provenance = record.get('input', {})
    if provenance.get('grounder') != configuration.grounder:
        raise ValueError('Grounder mismatch')
    for kind in ('domain', 'problem'):
        if provenance.get(f'{kind}_sha256') != entry[f'{kind}_sha256']:
            raise ValueError('Result input hash mismatch')
    budget = Fraction(record['budget'])
    actual = []
    for answer in record['answers']:
        costs = tuple(Fraction(answer[key]) for key in FIELDS)
        if costs[1] > budget or not answer.get('replayed'):
            raise ValueError('Budget failure or missing replay')
        policy = {}
        for item in answer['policy']:
            state = frozenset(item['state'])
            if state in policy:
                raise ValueError('Duplicate original policy state')
            policy[state] = item['action']
        if replay_policy(task, policy) != costs:
            raise ValueError('Independent policy replay mismatch')
        actual.append(costs)
    wanted = [tuple(Fraction(v) for v in row) for row in expected]
    if sorted(actual) != sorted(wanted):
        raise ValueError(f'Expected {wanted}, got {actual}')
    if algorithm == 'repeated':
        rounds = record.get('rounds', [])
        if len(rounds) != len(actual) + 1 or record['counters'].get('scalar_calls') != len(rounds):
            raise ValueError('Missing constrained scalar solves or final certificate')
        threshold = None
        for step, costs in zip(rounds, actual):
            cmin, cmax, umin, umax = costs
            vector = cmin, cmax, task.maximum_utility - umin, task.maximum_utility - umax
            if (step.get('status') != 'optimal' or step.get('complete') is not True or
                    step.get('loss_min_lt') != threshold or
                    step.get('vector') != [str(v) for v in vector]):
                raise ValueError('Invalid constrained scalar optimum trace')
            if threshold is not None and vector[3] >= Fraction(threshold):
                raise ValueError('Constrained scalar threshold did not strictly improve')
            threshold = str(vector[3])
        last = rounds[-1]
        if (last.get('status') != 'infeasible' or last.get('complete') is not True or
                last.get('loss_min_lt') != threshold or last.get('vector') is not None):
            raise ValueError('Missing final constrained infeasibility certificate')
    return {'policies': len(actual), 'costs': [[str(v) for v in row] for row in actual]}
