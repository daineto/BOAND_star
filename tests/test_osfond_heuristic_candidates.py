"""Independent original-policy checks for diagnostic utility-bound candidates."""
from fractions import Fraction as F
import math
import random
import unittest

from pyperplan.task import Operator, Task

from analysis.osfond_heuristic_candidates import UtilityBounds, partial_bounds, study
from planner.costs import WeightedTask
from planner.osfond import AccountingState, OSFONDTask, UtilityVariable, evaluate_policy
from planner.osfond import RobustQuery, search
from planner.osfond.heuristics import AndOrUtilityBounds, IndependentUtilityBounds, LookaheadTimeout
from planner.osfond.search import policy_bounds
from tests.test_osfond_compilation import make_task, original_oracle, compile_choices
from tests import test_osfond_search as query_tests


class UtilityCandidateTests(unittest.TestCase):
    def test_generalized_maxsum_minsum_keep_distinct_suffix_bounds(self):
        task = make_task({0: [('risky', [1, 2], 1)]}, {0: 0, 1: 0, 2: 100})
        model = AndOrUtilityBounds(task, depth=1)
        self.assertEqual(policy_bounds(evaluate_policy(task, {}), RobustQuery(1), model.estimate),
                         (0, 0, 100, 0))

    def test_intermediate_cache_reuse_and_budget_depth_keys(self):
        task = make_task({0: [('split', [1, 2], 1)],
                          1: [('join-left', [3], 1)], 2: [('join-right', [3], 1)]},
                         {0: 0, 1: 0, 2: 0, 3: 10})
        model = AndOrUtilityBounds(task, depth=2)
        model.estimate(task.initial_state, 2)
        stats = model.cache_statistics()['lookahead_state_budget_depth']
        self.assertGreater(stats['hits'], 0)  # Both paths reach s3 at depth 0.
        shared = frozenset({'s3'})
        model.lookahead(shared, 0, 0)
        self.assertEqual(model.lookahead.cache_info().hits, stats['hits'] + 1)
        misses = model.lookahead.cache_info().misses
        model.lookahead(shared, F(1, 2), 0)
        model.lookahead(shared, 0, 1)
        self.assertEqual(model.lookahead.cache_info().misses, misses + 2)
        bounded = AndOrUtilityBounds(task, maxsize=2)
        for budget in (0, 1, 2, 3):
            bounded.estimate(task.initial_state, budget)
        self.assertLessEqual(bounded.lookahead.cache_info().currsize, 2)
        self.assertLessEqual(bounded.cutoff.evaluate.cache_info().currsize, 2)

    def test_interrupted_lookahead_never_caches_an_incomplete_backup(self):
        task = make_task({0: [('split', [1, 2], 1)]}, {0: 0, 1: 1, 2: 10})
        checks = 0
        def expired():
            nonlocal checks
            checks += 1
            return checks >= 4
        model = AndOrUtilityBounds(task, depth=2, expired=expired)
        with self.assertRaises(LookaheadTimeout):
            model.estimate(task.initial_state, 1)
        model.expired = None
        expected = AndOrUtilityBounds(task, depth=2).estimate(task.initial_state, 1)
        self.assertEqual(model.estimate(task.initial_state, 1), expected)
        result = search(task, RobustQuery(1), heuristic='andor', timeout=0)
        self.assertFalse(result.complete)
        self.assertEqual(result.answers, [])
        self.assertIn('lookahead_state_budget_depth', result.heuristic_cache)

    def test_empty_utility_and_invalid_depth_configuration(self):
        base = WeightedTask(Task('empty', set(), frozenset(), frozenset(), []), {})
        task = OSFONDTask(base, ())
        self.assertEqual(IndependentUtilityBounds(task).estimate(task.initial_state, 0), (0, 0))
        for heuristic in ('utility-sum', 'andor'):
            result = search(task, RobustQuery(0), heuristic=heuristic)
            self.assertTrue(result.complete)
            self.assertEqual(result.answers[0].evaluation.vector, (0, 0, 0, 0))
        for depth in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                search(task, RobustQuery(0), heuristic='andor', lookahead_depth=depth)
        with self.assertRaises(ValueError):
            search(task, RobustQuery(0), heuristic='hmax', lookahead_depth=1)

    def test_independent_losses_add_and_frozen_suffix_is_exact(self):
        original = WeightedTask(Task('missing', {'a', 'b'}, frozenset(), frozenset(), []), {})
        task = OSFONDTask(original, (UtilityVariable.boolean('a', F(3, 2)),
                                    UtilityVariable.boolean('b', 2)))
        model = UtilityBounds(task)
        self.assertEqual(model.relaxation.evaluate(task.initial_state, 0), 2)
        self.assertEqual(model.independent(task.initial_state, 0), F(7, 2))
        self.assertEqual(model.lookahead(AccountingState(task.initial_state, 1), 0, 3), (2, 2))
        self.assertEqual(model.lookahead(AccountingState(task.initial_state, 2), 0, 3), (0, 0))

    def test_outcome_backup_must_distinguish_best_and_worst_loss(self):
        task = make_task({0: [('risky', [1, 2], 1)]}, {0: 0, 1: 0, 2: 100})
        model = UtilityBounds(task)
        self.assertEqual(model.independent(task.initial_state, 1), 0)
        self.assertEqual(model.lookahead(task.initial_state, 1, 1), (100, 0))
        exact = original_oracle(task, {task.initial_state: 'risky'})
        self.assertEqual((task.maximum_utility - exact[2], task.maximum_utility - exact[3]),
                         (100, 0))
        # A worst-loss estimate of 100 cannot be reused as a best-loss bound.
        self.assertGreater(model.lookahead(task.initial_state, 1, 1)[0],
                           task.maximum_utility - exact[3])

    def test_lookahead_recovers_deleted_resource_interaction(self):
        ops = [Operator('take-a', {'token'}, {'a'}, {'token'}),
               Operator('take-b', {'token'}, {'b'}, {'token'})]
        task = OSFONDTask(WeightedTask(Task('exclusive', {'token', 'a', 'b'},
                                           frozenset({'token'}), frozenset(), ops),
                                      {'take-a': 1, 'take-b': 1}),
                          (UtilityVariable.boolean('a', 1), UtilityVariable.boolean('b', 1)))
        model = UtilityBounds(task)
        self.assertEqual(model.independent(task.initial_state, 1), 0)
        self.assertEqual(model.lookahead(task.initial_state, 1, 1), (1, 1))
        self.assertEqual(model.lookahead(task.initial_state, F(1, 2), 1), (2, 2))

    def test_retry_lookahead_is_a_relaxation_of_stationary_robust_policies(self):
        task = make_task({0: [('retry', [0, 1], F(1, 2))]}, {0: 0, 1: 100})
        model = UtilityBounds(task)
        # History-dependent retry-then-stop choices are permitted in lookahead.
        # This is safe optimism, not a certificate of a stationary completion.
        self.assertEqual(model.lookahead(task.initial_state, 2, 4), (100, 0))
        for invalid in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                model.lookahead(task.initial_state, 2, invalid)

    def test_partial_bounds_against_independent_robust_completions(self):
        rng = random.Random(2911)
        checked = 0
        for _ in range(100):
            task = make_task({s: [(f'a{s}', sorted({rng.randrange(5), rng.randrange(5)}),
                                   F(rng.randrange(1, 7), 2))] for s in range(4)},
                             {s: rng.randrange(20) for s in range(5)})
            choices = {frozenset({f's{s}'}): f'a{s}' for s in range(4) if rng.random() < .6}
            try:
                cmin, cmax, umin, umax = original_oracle(task, choices)
            except ValueError:
                continue
            if cmax == math.inf:
                continue
            exact = cmin, cmax, task.maximum_utility - umin, task.maximum_utility - umax
            compiled = compile_choices(task, choices)
            model = UtilityBounds(task)
            for _ in range(4):
                partial = {s: a for s, a in compiled.items() if rng.random() < .6}
                bounds = partial_bounds(evaluate_policy(task, partial), cmax,
                                        lambda s, b: model.lookahead(s, b, 2))
                self.assertTrue(all(h <= value for h, value in zip(bounds, exact)))
                checked += 1
            self.assertEqual(partial_bounds(evaluate_policy(task, compiled), cmax,
                                           lambda s, b: model.lookahead(s, b, 2)), exact)
        self.assertGreater(checked, 100)

    def test_exhaustive_stationary_policy_study(self):
        result = study(count=12, seed=2912)
        self.assertEqual(result['stationary_maps'], 12 * 81)
        self.assertEqual(result['budget_cases'], 60)
        self.assertGreater(result['feasible_policy_checks'], 60)


class UtilitySumSearchTests(query_tests.RobustSearchTests):
    """Complete fronts and nondominated representatives for all query modes."""
    def compare_oracle(self, task, query, **options):
        options['heuristic'] = 'utility-sum'
        return super().compare_oracle(task, query, **options)


class AndOrSearchTests(query_tests.RobustSearchTests):
    def compare_oracle(self, task, query, **options):
        options['heuristic'] = 'andor'
        options.setdefault('lookahead_depth', 2)
        return super().compare_oracle(task, query, **options)

    def test_depths_zero_through_three_preserve_complete_query_fronts(self):
        rng = random.Random(2913)
        for _ in range(12):
            task = make_task({s: [(f'a{s}_{i}', sorted({rng.randrange(4), rng.randrange(4)}),
                                   F(rng.randrange(1, 5), 2)) for i in range(2)] for s in range(4)},
                             {s: rng.randrange(20) for s in range(4)})
            for mode in (('umin',), ('umax',), ('umin', 'umax')):
                query = RobustQuery(F(rng.randrange(9), 2), mode)
                for depth in range(4):
                    self.compare_oracle(task, query, lookahead_depth=depth)


class AdaptiveAndOrSearchTests(query_tests.RobustSearchTests):
    def compare_oracle(self, task, query, **options):
        options['heuristic'] = 'andor-adaptive'
        options['lookahead_depth'] = 6
        return super().compare_oracle(task, query, **options)


if __name__ == '__main__':
    unittest.main()
