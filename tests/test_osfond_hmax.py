"""Published recurrence and FOND policy-bound validation, using exact oracles."""
from fractions import Fraction as F
import math
import random
import unittest

from pyperplan.task import Task
from planner.costs import WeightedTask
from planner.osfond import OSFONDTask, UtilityVariable, evaluate_policy, project_policy, RobustQuery
from planner.osfond.heuristics import BoundSensitiveHMax, RelaxedAction, bound_sensitive_hmax
from planner.osfond.search import policy_bounds
from tests.test_osfond_compilation import make_task, original_oracle, compile_choices
from tests import test_osfond_search as query_tests


class PublishedRecurrenceTests(unittest.TestCase):
    def test_achiever_filter_includes_action_own_secondary_cost(self):
        actions = (RelaxedAction({'s'}, {'g'}, 3, 0), RelaxedAction({'s'}, {'g'}, 0, 7))
        self.assertEqual(bound_sensitive_hmax(actions, {'s'}, {'g'}, 2), 7)
        self.assertEqual(bound_sensitive_hmax(actions, {'s'}, {'g'}, 3), 0)
        chain = (RelaxedAction({'s'}, {'p'}, 2, 0),
                 RelaxedAction({'p'}, {'g'}, 2, 0), RelaxedAction({'s'}, {'g'}, 0, 7))
        self.assertEqual(bound_sensitive_hmax(chain, {'s'}, {'g'}, 3), 7)
        self.assertEqual(bound_sensitive_hmax(chain, {'s'}, {'g'}, 4), 0)

    def test_published_max_aggregation_differs_from_archived_utility_sum(self):
        base = Task('unreachable', {'a', 'b'}, frozenset(), frozenset(), [])
        task = OSFONDTask(WeightedTask(base, {}),
                          (UtilityVariable.boolean('a', 1), UtilityVariable.boolean('b', 1)))
        model = BoundSensitiveHMax(task)
        self.assertEqual(model.evaluate(task.initial_state, 0), 1)
        exact = evaluate_policy(task, task.terminal_extension({}, task.initial_state))
        self.assertEqual(exact.loss_min, 2)
        self.assertEqual(exact.loss_max, 2)

    def test_zero_cost_fixed_points_unreachable_facts_and_goal_awareness(self):
        actions = (RelaxedAction({'p'}, {'q'}, 0, 0),
                   RelaxedAction({'q'}, {'p', 'g'}, 0, 0))
        self.assertEqual(bound_sensitive_hmax(actions, {'p'}, {'g'}, 0), 0)
        self.assertEqual(bound_sensitive_hmax(actions, set(), {'g'}, 0), math.inf)
        self.assertEqual(bound_sensitive_hmax(actions, {'g'}, {'g'}, 0), 0)
        self.assertEqual(bound_sensitive_hmax((), set(), set(), 0), 0)

    def test_budget_is_part_of_cache_key_and_rational_threshold_is_exact(self):
        task = make_task({0: [('gain', [1], F(1, 3))]}, {0: 0, 1: 10})
        model = BoundSensitiveHMax(task, maxsize=2)
        self.assertEqual(model.evaluate(task.initial_state, F(1, 3)), 0)
        self.assertEqual(model.evaluate(task.initial_state, F(1, 4)), 10)
        self.assertEqual(model.evaluate(task.initial_state, 0), 10)
        self.assertEqual(model.evaluate.cache_info().currsize, 2)
        with self.assertRaises(ValueError):
            model.evaluate(task.initial_state, math.inf)

    def test_deterministic_state_estimates_against_enumerated_exact_budget_paths(self):
        rng = random.Random(2904)
        for _ in range(60):
            utilities = {s: rng.randrange(15) for s in range(5)}
            actions = {s: [(f'a{s}_{i}', [rng.randrange(5)], F(rng.randrange(1, 9), 2))
                           for i in range(2)] for s in range(4)}
            task = make_task(actions, utilities)
            model = BoundSensitiveHMax(task)
            previous = math.inf
            for budget in (0, F(1, 2), 1, 2, 4, 8):
                loss = math.inf
                todo = [(task.initial_state, (), 0)]
                while todo:
                    state, path, cost = todo.pop()
                    if state in path or cost > budget:
                        continue
                    loss = min(loss, task.maximum_utility - task.utility(state))
                    for action in task.actions(state):
                        if action.kind == 'original':
                            todo.append((action.successors[0], path + (state,), cost + action.execution))
                estimate = model.evaluate(task.initial_state, budget)
                self.assertLessEqual(estimate, loss)
                self.assertGreaterEqual(previous, estimate)
                previous = estimate

    def test_all_four_partial_bounds_against_known_robust_completions(self):
        rng = random.Random(2905)
        checked = 0
        for _ in range(150):
            utilities = {s: rng.randrange(20) for s in range(5)}
            actions = {s: [(f'a{s}', sorted({rng.randrange(5), rng.randrange(5)}),
                             F(rng.randrange(1, 9), 2))] for s in range(4)}
            task = make_task(actions, utilities)
            choices = {frozenset({f's{s}'}): f'a{s}' for s in range(4) if rng.random() < .6}
            compiled = compile_choices(task, choices)
            try:
                cmin, cmax, umin, umax = original_oracle(task, project_policy(compiled))
            except ValueError:
                continue
            if cmax == math.inf:
                continue
            exact = (cmin, cmax, task.maximum_utility - umin, task.maximum_utility - umax)
            query, model = RobustQuery(cmax), BoundSensitiveHMax(task)
            for _ in range(4):
                partial = {s: a for s, a in compiled.items() if rng.random() < .6}
                evaluation = evaluate_policy(task, partial)
                bounds = policy_bounds(evaluation, query, model.estimate)
                self.assertTrue(all(b <= v for b, v in zip(bounds, exact)), (bounds, exact))
                checked += 1
            closed = evaluate_policy(task, compiled)
            self.assertEqual(policy_bounds(closed, query, model.estimate), exact)
        self.assertGreater(checked, 100)


class HMaxSearchTests(query_tests.RobustSearchTests):
    """Apply the same complete original-policy/frontier contract to informed search."""
    def compare_oracle(self, task, query, **options):
        options['heuristic'] = 'hmax'
        return super().compare_oracle(task, query, **options)


if __name__ == '__main__':
    unittest.main()
