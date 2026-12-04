"""Query coverage and 4D representatives against exhaustive original policies."""
from fractions import Fraction as F
from itertools import product
import math
import random
import unittest

from planner.osfond import RobustQuery, search, project_policy
from tests.test_osfond_compilation import make_task, original_oracle


def enumerated_policies(task):
    states, reached = [task.initial_state], {task.initial_state}
    for state in states:
        for action in task.actions(state):
            if action.kind == 'original':
                for child in action.successors:
                    if child not in reached:
                        reached.add(child); states.append(child)
    choices = [[None] + [a.name for a in task.actions(s) if a.kind == 'original'] for s in states]
    records = set()
    for selection in product(*choices):
        strategy = {s: name for s, name in zip(states, selection) if name is not None}
        try:
            cmin, cmax, umin, umax = original_oracle(task, strategy)
        except ValueError:
            continue
        records.add((cmin, cmax, task.maximum_utility - umin, task.maximum_utility - umax))
    return records


def dominates(left, right):
    return left != right and all(x <= y for x, y in zip(left, right))


class RobustSearchTests(unittest.TestCase):
    def compare_oracle(self, task, query, **options):
        records = {v for v in enumerated_policies(task) if v[1] <= query.budget}
        projected = {query.objectives(v) for v in records}
        expected = {p for p in projected if not any(dominates(q, p) for q in projected)}
        result = search(task, query, **options)
        self.assertTrue(result.complete)
        actual = set()
        for answer in result.answers:
            evaluation = answer.evaluation
            actual.add(query.objectives(evaluation.vector))
            self.assertTrue(evaluation.closed and evaluation.proper)
            cmin, cmax, umin, umax = original_oracle(task, project_policy(answer.strategy))
            independent = (cmin, cmax, task.maximum_utility - umin, task.maximum_utility - umax)
            self.assertEqual(independent, evaluation.vector)
            self.assertFalse(any(dominates(v, independent) for v in records))
        self.assertEqual(actual, expected)
        self.assertEqual(len(result.answers), len(expected))
        return result

    def test_orders_put_requested_losses_then_budget_then_remaining_dimensions(self):
        self.assertEqual(RobustQuery(1).order, (2, 3, 1, 0))
        self.assertEqual(RobustQuery(1, ('umin',)).order, (2, 1, 0, 3))
        self.assertEqual(RobustQuery(1, ('umax',)).order, (3, 1, 0, 2))

    def test_tradeoff_front_and_scalar_queries(self):
        task = make_task({0: [('risky', [1, 2], 1), ('safe', [3], 2)]},
                         {0: 0, 1: 10, 2: 100, 3: 50})
        result = self.compare_oracle(task, RobustQuery(2))
        self.assertEqual({(s.evaluation.u_min, s.evaluation.u_max) for s in result.answers},
                         {(10, 100), (50, 50)})
        for budget, utilities in product((0, F(1, 2), 1, 2), (('umin',), ('umax',))):
            self.compare_oracle(task, RobustQuery(budget, utilities))

    def test_archived_dominated_representative_counterexample(self):
        task = make_task({0: [('cheap', [1, 2], 1), ('expensive', [1, 2], 2)],
                          1: [('upgrade', [3], 5)]}, {0: 0, 1: 10, 2: 100, 3: 10})
        for utilities in (('umin',), ('umax',), ('umin', 'umax')):
            result = self.compare_oracle(task, RobustQuery(10, utilities))
            self.assertEqual(len(result.answers), 1)
            e = result.answers[0].evaluation
            self.assertEqual((e.c_min, e.c_max, e.u_min, e.u_max), (1, 1, 10, 100))

    def test_shared_states_use_one_decision_with_the_worst_prefix_budget(self):
        task = make_task({0: [('split', [1, 2], 1)], 1: [('short', [3], 1)],
                          2: [('long', [3], 4)], 3: [('gain', [4], 2)]},
                         {0: 0, 1: 0, 2: 0, 3: 10, 4: 100})
        self.compare_oracle(task, RobustQuery(6))
        result = self.compare_oracle(task, RobustQuery(7))
        self.assertEqual(result.answers[0].evaluation.u_min, 100)
        for answer in result.answers:
            self.assertEqual(sum(s == frozenset({'s3'}) for s in answer.strategy), 1)

    def test_finite_robust_budget_excludes_retry_cycles(self):
        task = make_task({0: [('retry', [0, 1], F(1, 10))]}, {0: 0, 1: 100})
        result = self.compare_oracle(task, RobustQuery(10000000))
        self.assertEqual(result.answers[0].evaluation.vector, (0, 0, 100, 100))
        self.assertGreater(result.counters['pruned_budget'], 0)

    def test_large_utilities_and_closed_traps_do_not_overflow(self):
        huge = 10 ** 400
        task = make_task({0: [('trap', [0], 1)]}, {0: 0, 1: huge})
        result = self.compare_oracle(task, RobustQuery(huge))
        self.assertEqual(result.answers[0].evaluation.vector, (0, 0, huge, huge))

    def test_limits_are_explicit_incomplete_outcomes(self):
        task = make_task({0: [('go', [1], 1)]}, {0: 0, 1: 1})
        for limits in ({'max_expansions': 0}, {'timeout': 0}):
            result = search(task, RobustQuery(1), **limits)
            self.assertFalse(result.complete)
        for invalid in ({'max_expansions': True}, {'max_expansions': -1},
                        {'timeout': math.inf}, {'heuristic': 'conditioned'}):
            with self.assertRaises(ValueError):
                search(task, RobustQuery(1), **invalid)

    def test_invalid_queries(self):
        for budget in (-1, math.inf, math.nan, True):
            with self.assertRaises(ValueError):
                RobustQuery(budget)
        with self.assertRaises(ValueError):
            RobustQuery(1, cost='cmin')
        with self.assertRaises(ValueError):
            RobustQuery(1, ('unknown',))

    def test_random_complete_fronts_and_representatives(self):
        rng = random.Random(1903)
        for _ in range(35):
            utilities = {s: rng.randrange(20) for s in range(5)}
            actions = {s: [(f'a{s}_{i}', sorted({rng.randrange(5), rng.randrange(5)}),
                              F(rng.randrange(1, 12), 2)) for i in range(2)] for s in range(4)}
            task = make_task(actions, utilities)
            for mode in (('umin',), ('umax',), ('umin', 'umax')):
                self.compare_oracle(task, RobustQuery(F(rng.randrange(0, 31), 2), mode))


if __name__ == '__main__':
    unittest.main()
