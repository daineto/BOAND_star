"""Independent graph and terminal-value oracles for the OS/FOND compilation."""
from fractions import Fraction as F
import math
import random
import unittest

from pyperplan.task import Operator, Task
from planner.costs import WeightedTask
from planner.policy_metrics import prefix_bounds
from planner.osfond import (OSFONDTask, UtilityVariable, UtilityValue, AccountingState,
                            evaluate_policy, project_policy)


def make_task(actions, utilities):
    """One-hot original states, no meaningful original hard goal."""
    facts = {f's{s}' for s in utilities}
    operators, costs = [], {}
    for source, alternatives in actions.items():
        for name, targets, cost in alternatives:
            costs[name] = cost
            for i, target in enumerate(targets):
                operators.append(Operator(f'{name}_detdup_{i}', {f's{source}'},
                                          {f's{target}'}, {f's{source}'}))
    base = Task('osfond', facts, frozenset({'s0'}), frozenset({'s0'}), operators)
    variable = UtilityVariable.one_hot('value', {f's{s}': u for s, u in utilities.items()})
    return OSFONDTask(WeightedTask(base, costs), (variable,))


def original_oracle(task, strategy):
    """Enumerate simple original trajectories, terminal values and cycles.

    Terminal utility is sampled from the original end state, without using
    compiled loss costs or the shared metric evaluator.
    """
    terminals, reachable, cyclic = {}, set(), False
    todo = [(task.initial_state, (), 0)]
    graph = {}
    while todo:
        state, path, cost = todo.pop()
        reachable.add(state)
        if state in path:
            cyclic = True
            continue
        name = strategy.get(state)
        if name is None:
            low, high = terminals.get(state, (math.inf, 0))
            terminals[state] = min(low, cost), max(high, cost)
            continue
        choices = [a for a in task.actions(state) if a.kind == 'original' and a.name == name]
        if len(choices) != 1:
            raise ValueError('Invalid original policy')
        action = choices[0]
        graph[state] = action.successors
        todo.extend((t, path + (state,), cost + action.execution) for t in action.successors)
    # Independent forward path enumeration for each state's ability to stop.
    for root in reachable:
        seen, pending = {root}, [root]
        for state in pending:
            for child in graph.get(state, ()):
                if child not in seen:
                    seen.add(child); pending.append(child)
        if not seen & terminals.keys():
            raise ValueError('Improper original policy')
    return (min(low for low, _ in terminals.values()),
            math.inf if cyclic else max(high for _, high in terminals.values()),
            min(task.utility(s) for s in terminals), max(task.utility(s) for s in terminals))


def compile_choices(task, choices):
    result = {}
    reached, pending = {task.initial_state}, [task.initial_state]
    for state in pending:
        name = choices.get(state)
        if name is None:
            result = task.terminal_extension(result, state)
            continue
        action = next(a for a in task.actions(state) if a.kind == 'original' and a.name == name)
        result[state] = action
        for child in action.successors:
            if child not in reached:
                reached.add(child); pending.append(child)
    return result


def prefix_oracle(edges, costs, d):
    best, worst, loopy = {}, {}, set()
    todo = [(0, (), 0)]
    while todo:
        state, path, total = todo.pop()
        if state in path:
            index = path.index(state)
            if sum(costs[s][d] for s in path[index:]) > 0:
                loopy.update(path[index:])
            continue
        best[state] = min(best.get(state, math.inf), total)
        worst[state] = max(worst.get(state, 0), total)
        todo.extend((t, path + (state,), total + costs[state][d]) for t in edges.get(state, ()))
    todo = list(loopy)
    for state in todo:
        for child in edges.get(state, ()):
            if child not in loopy:
                loopy.add(child); todo.append(child)
    worst.update(dict.fromkeys(loopy, math.inf))
    return best, worst


class NonnegativeMetricsTests(unittest.TestCase):
    def test_zero_cycle_is_bounded_in_loss_but_positive_execution_is_unbounded(self):
        result = prefix_bounds(0, {0: [1, 3], 1: [2], 2: [1, 4]},
                               {0: (1, 0), 1: (F(1, 2), 0), 2: (2, 0)})
        self.assertEqual(result.maximum[0], {0: 0, 1: math.inf, 2: math.inf, 3: 1, 4: math.inf})
        self.assertEqual(result.maximum[1], {s: 0 for s in range(5)})

    def test_random_nonnegative_graphs_against_simple_path_cycle_oracle(self):
        rng = random.Random(901)
        for _ in range(200):
            n = rng.randrange(2, 8)
            edges = {s: [s+1] + [t for t in range(n) if t != s+1 and rng.random() < .18]
                     for s in range(n-1)}
            costs = {s: tuple(F(rng.randrange(5), 3) for _ in range(3)) for s in edges}
            result = prefix_bounds(0, edges, costs, dimensions=3)
            for d in range(3):
                self.assertEqual((result.minimum[d], result.maximum[d]), prefix_oracle(edges, costs, d))

    def test_validation_and_unordered_states(self):
        self.assertEqual(prefix_bounds(None, {None: [frozenset()]}, {None: (0, 0)}).maximum[0],
                         {None: 0, frozenset(): 0})
        for row in ((-1, 0), (math.inf, 0), (0,), (True, 0)):
            with self.assertRaises(ValueError):
                prefix_bounds(0, {0: [1]}, {0: row})


class CompilationTests(unittest.TestCase):
    def test_empty_original_policy_and_canonical_suffix(self):
        task = make_task({}, {0: F(1, 2)})
        # Add a second Boolean utility variable; total terminal utility is additive.
        task = OSFONDTask(task.original, (*task.variables, UtilityVariable.boolean('missing', 4, 1)))
        strategy = task.terminal_extension({}, task.initial_state)
        result = evaluate_policy(task, strategy)
        self.assertTrue(result.closed and result.proper)
        self.assertEqual((result.c_min, result.c_max, result.u_min, result.u_max), (0, 0, F(3, 2), F(3, 2)))
        self.assertEqual((result.loss_min, result.loss_max), (3, 3))
        self.assertEqual(project_policy(strategy), {})
        self.assertEqual(len(strategy), 3)  # Stop and exactly two accounting actions.
        for state, action in strategy.items():
            if isinstance(state, AccountingState):
                self.assertEqual(action.kind, 'account')
                self.assertEqual(action.successors[0].original, task.initial_state)
                self.assertEqual(action.successors[0].index, state.index + 1)

    def test_no_utility_variables_or_original_actions(self):
        original = make_task({}, {0: 0}).original
        task = OSFONDTask(original, ())
        result = evaluate_policy(task, task.terminal_extension({}, task.initial_state))
        self.assertEqual(result.vector, (0, 0, 0, 0))
        self.assertTrue(result.proper)

    def test_original_goal_does_not_force_osfond_to_stop(self):
        task = make_task({0: [('go', [1], 2)]}, {0: 0, 1: 10})
        self.assertTrue(task.original.goal_reached(task.initial_state))
        strategy = compile_choices(task, {frozenset({'s0'}): 'go'})
        result = evaluate_policy(task, strategy)
        self.assertEqual((result.c_min, result.c_max, result.u_min, result.u_max), (2, 2, 10, 10))

    def test_cycles_charge_no_repeated_utility_and_terminal_values_are_frozen(self):
        task = make_task({0: [('retry', [0, 1, 2], F(1, 2))]}, {0: 3, 1: 10, 2: 2})
        strategy = compile_choices(task, {frozenset({'s0'}): 'retry'})
        result = evaluate_policy(task, strategy)
        self.assertTrue(result.closed and result.proper)
        self.assertEqual((result.c_min, result.c_max, result.u_min, result.u_max), (F(1, 2), math.inf, 2, 10))
        self.assertEqual((result.loss_min, result.loss_max), (0, 8))
        self.assertEqual(original_oracle(task, project_policy(strategy)),
                         (result.c_min, result.c_max, result.u_min, result.u_max))

    def test_repeated_original_value_does_not_accumulate_reward(self):
        task = make_task({0: [('visit', [1], 1)], 1: [('return', [0, 2], 1)]},
                         {0: 0, 1: 100, 2: 2})
        strategy = compile_choices(task, {frozenset({'s0'}): 'visit', frozenset({'s1'}): 'return'})
        result = evaluate_policy(task, strategy)
        self.assertEqual((result.u_min, result.u_max), (2, 2))

    def test_invalid_utilities_and_incomplete_value_assignments(self):
        for value in (-1, math.inf, math.nan, True):
            with self.assertRaises(ValueError):
                UtilityVariable.boolean('f', value)
        with self.assertRaises(ValueError):
            UtilityVariable('x', (UtilityValue('a', 1), UtilityValue('b', 2)))
        task = make_task({}, {0: 0})
        with self.assertRaises(ValueError):
            OSFONDTask(task.original, (UtilityVariable('x', (UtilityValue('a', 1, requires={'missing'}),)),))
        with self.assertRaises(ValueError):
            OSFONDTask(task.original, (task.variables[0], task.variables[0]))

    def test_missing_utility_value_on_an_outcome_fails_before_pruning(self):
        original = make_task({0: [('go', [1], 1)]}, {0: 0, 1: 0}).original
        task = OSFONDTask(original, (UtilityVariable('v', (UtilityValue('only', 1, requires={'s0'}),)),))
        with self.assertRaisesRegex(ValueError, 'no unique value'):
            task.actions(task.initial_state)

    def test_random_policy_correspondence_and_exact_identities(self):
        rng = random.Random(902)
        for _ in range(120):
            utilities = {s: F(rng.randrange(20), 3) for s in range(5)}
            actions = {s: [(f'a{s}', sorted({rng.randrange(5), rng.randrange(5)}),
                             F(rng.randrange(1, 9), 2))] for s in range(4)}
            task = make_task(actions, utilities)
            choices = {frozenset({f's{s}'}): f'a{s}' for s in range(4) if rng.random() < .7}
            compiled = compile_choices(task, choices)
            result = evaluate_policy(task, compiled)
            try:
                expected = original_oracle(task, project_policy(compiled))
            except ValueError:
                self.assertFalse(result.proper)
                continue
            self.assertTrue(result.closed and result.proper)
            self.assertEqual((result.c_min, result.c_max, result.u_min, result.u_max), expected)
            self.assertEqual(result.loss_min, task.maximum_utility - expected[3])
            self.assertEqual(result.loss_max, task.maximum_utility - expected[2])


if __name__ == '__main__':
    unittest.main()
