"""Diagnostic loss bounds; deliberately not selectable by production search.

Reimplement the archived utility-bound ideas with exact arithmetic, the current
terminal semantics, and distinct best/worst loss estimates. Run the bounded
original-policy oracle study with ``python -m analysis.osfond_heuristic_candidates``.
"""
import argparse
from functools import lru_cache
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random

from pyperplan.task import Operator, Task

from analysis.osfond_replay import replay_policy
from planner.costs import WeightedTask, nonnegative_cost
from planner.osfond import AccountingState, OSFONDTask, UtilityVariable
from planner.osfond.heuristics import BoundSensitiveHMax, hmax_facts


class UtilityBounds:
    """Independent variable losses and depth-limited outcome-aware backups.

    ``lookahead`` returns (worst-loss lower bound, best-loss lower bound).
    Caches include logical state, exact remaining budget and depth. History and
    budget dependent choices relax the stationary-policy requirement.
    """
    version = 'diagnostic-utility-bounds-v1'

    def __init__(self, task, maxsize=65536):
        self.task = task
        self.relaxation = BoundSensitiveHMax(task, maxsize=maxsize)
        self.independent = lru_cache(maxsize=maxsize)(self._independent)
        self.lookahead = lru_cache(maxsize=maxsize)(self._lookahead)

    def _independent(self, state, budget):
        budget = nonnegative_cost(budget)
        if isinstance(state, AccountingState):
            # The frozen suffix has no remaining decisions or execution cost.
            return sum(v.maximum - v.value(state.original).utility
                       for v in self.task.variables[state.index:])
        self.task.utility(state)  # Validate the utility partition.
        secondary = hmax_facts(self.relaxation.actions,
                               self.relaxation.facts(state), 'execution')
        total = 0
        for variable in self.task.variables:
            reachable_utilities = []
            for value in variable.values:
                literals = ({self.relaxation.literal(f, True) for f in value.requires} |
                            {self.relaxation.literal(f, False) for f in value.forbids})
                distance = max((secondary.get(f, float('inf')) for f in literals), default=0)
                if distance <= budget:
                    reachable_utilities.append(value.utility)
            # Stopping now supplies at least the current value at zero cost.
            total += variable.maximum - max(reachable_utilities)
        return total

    def _lookahead(self, state, budget, depth):
        budget = nonnegative_cost(budget)
        if type(depth) is not int or depth < 0:
            raise ValueError('Lookahead depth must be a nonnegative integer')
        base = self.independent(state, budget)
        if depth == 0 or isinstance(state, AccountingState):
            return base, base
        stop = self.task.maximum_utility - self.task.utility(state)
        worst, best = stop, stop
        for action in self.task.actions(state):
            if action.kind != 'original' or action.execution > budget:
                continue
            children = [self.lookahead(child, budget - action.execution, depth - 1)
                        for child in action.successors]
            worst = min(worst, max(pair[0] for pair in children))
            best = min(best, min(pair[1] for pair in children))
        # Both constituents are lower bounds. Taking max explicitly retains
        # the cutoff bound, without assuming its Bellman consistency.
        return max(base, worst), max(base, best)


def partial_bounds(evaluation, budget, estimate):
    """Diagnostic counterpart of policy_bounds with separate suffix metrics."""
    if evaluation.c_max > budget:
        raise ValueError('Partial policy already exceeds the robust budget')
    low, high = [], []
    for state in evaluation.pending | evaluation.goals:
        worst, best = ((0, 0) if state in evaluation.goals else
                       estimate(state, budget - evaluation.prefixes.maximum[0][state]))
        low.append(evaluation.prefixes.minimum[1][state] + best)
        high.append(evaluation.prefixes.maximum[1][state] + worst)
    return (evaluation.c_min, evaluation.c_max,
            max(high, default=float('inf')), min(low, default=float('inf')))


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
