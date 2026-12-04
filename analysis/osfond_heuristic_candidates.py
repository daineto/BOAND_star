"""Oracle study of utility bounds now available in production search.

Reimplement the archived utility-bound ideas with exact arithmetic, the current
terminal semantics, and distinct best/worst loss estimates. Run the bounded
original-policy oracle study with ``python -m analysis.osfond_heuristic_candidates``.
"""
import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random

from pyperplan.task import Operator, Task

from analysis.osfond_replay import replay_policy
from planner.costs import WeightedTask
from planner.osfond import OSFONDTask, UtilityVariable
from planner.osfond.heuristics import AndOrUtilityBounds
from planner.osfond.search import RobustQuery, policy_bounds


class UtilityBounds:
    """Study facade over the shared implementations; no duplicate recurrence."""
    version = 'diagnostic-utility-bounds-v1'

    def __init__(self, task, maxsize=65536):
        self.model = AndOrUtilityBounds(task, maxsize=maxsize)
        self.relaxation = self.model.cutoff.relaxation
        self.independent = self.model.cutoff.evaluate
        self.lookahead = self.model.lookahead


def partial_bounds(evaluation, budget, estimate):
    """Study adapter using production MaxSum/MinSum with separate estimates."""
    if evaluation.c_max > budget:
        raise ValueError('Partial policy already exceeds the robust budget')
    return policy_bounds(evaluation, RobustQuery(budget), estimate)


def random_task(rng, index):
    """Four original one-hot states, two actions/state, several utility terms."""
    facts = frozenset(f's{s}' for s in range(4))
    ops, costs = [], {}
    for source in range(4):
        for choice in range(2):
            name = f'a{source}_{choice}'
            costs[name] = Fraction(rng.randrange(1, 7), 2)
            for i, target in enumerate(sorted({rng.randrange(4), rng.randrange(4)})):
                ops.append(Operator(f'{name}_detdup_{i}', {f's{source}'},
                                    {f's{target}'}, {f's{source}'}))
    original = WeightedTask(Task(f'candidate-{index}', facts, frozenset({'s0'}),
                                 frozenset(), ops), costs)
    return OSFONDTask(original, tuple(UtilityVariable.boolean(f's{s}', rng.randrange(12),
                                                             rng.randrange(12))
                                      for s in range(4)))


def study(count=80, seed=2910):
    """Enumerate all 81 stationary decision maps on each four-state task.

    Replay uses original operators and terminal utility, not compiled loss or
    the candidate recurrences. This is a correctness/strength study, not timing
    evidence or a scientific benchmark selection.
    """
    rng = random.Random(seed)
    result = dict(version=UtilityBounds.version, seed=seed, tasks=count,
                  stationary_maps=0, improper_maps=0, budget_cases=0,
                  feasible_policy_checks=0, katz_vs_sum_strict=0,
                  lookahead_worst_strict=[0, 0, 0], lookahead_best_strict=[0, 0, 0],
                  worst_exceeds_best=0)
    for index in range(count):
        task = random_task(rng, index)
        model = UtilityBounds(task)
        states = [frozenset({f's{s}'}) for s in range(4)]
        options = [[None] + [a.name for a in task.actions(s) if a.kind == 'original']
                   for s in states]
        records = []
        for selection in product(*options):
            policy = {s: name for s, name in zip(states, selection) if name is not None}
            result['stationary_maps'] += 1
            try:
                records.append(replay_policy(task, policy))
            except ValueError:
                result['improper_maps'] += 1
        for budget in (0, Fraction(1, 2), 1, 2, 4):
            root = task.initial_state
            katz = model.relaxation.evaluate(root, budget)
            independent = model.independent(root, budget)
            assert katz <= independent
            result['katz_vs_sum_strict'] += katz < independent
            levels = [model.lookahead(root, budget, depth) for depth in range(4)]
            assert levels[0] == (independent, independent)
            for previous, current in zip(levels, levels[1:]):
                assert all(a <= b for a, b in zip(previous, current))
            for depth in range(1, 4):
                result['lookahead_worst_strict'][depth-1] += levels[depth][0] > independent
                result['lookahead_best_strict'][depth-1] += levels[depth][1] > independent
            result['worst_exceeds_best'] += levels[3][0] > levels[3][1]
            for _, cmax, umin, umax in records:
                if cmax > budget:
                    continue
                exact = task.maximum_utility - umin, task.maximum_utility - umax
                for pair in levels:
                    assert all(h <= v for h, v in zip(pair, exact)), (pair, exact)
                result['feasible_policy_checks'] += 1
            result['budget_cases'] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tasks', type=int, default=80)
    parser.add_argument('--seed', type=int, default=2910)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.tasks <= 0:
        parser.error('--tasks must be positive')
    result = study(args.tasks, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
