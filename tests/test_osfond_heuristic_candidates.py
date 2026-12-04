"""Independent original-policy checks for diagnostic utility-bound candidates."""
from fractions import Fraction as F
import math
import random
import unittest

from pyperplan.task import Operator, Task

from analysis.osfond_heuristic_candidates import UtilityBounds, partial_bounds, study
from planner.costs import WeightedTask
from planner.osfond import AccountingState, OSFONDTask, UtilityVariable, evaluate_policy
from tests.test_osfond_compilation import make_task, original_oracle, compile_choices


class UtilityCandidateTests(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
