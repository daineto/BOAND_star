"""Independent positive-weight path/policy oracles and end-to-end search."""
from fractions import Fraction as F
from itertools import product
import json
import math
from pathlib import Path
import random
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from pyperplan.task import Operator, Task
from analysis.results import read_stats
from analysis.validate_policies import validate_policy, parse_policy
from planner.costs import WeightedTask
from planner.policy import Policy
from planner.search import (update_g_brute, extend_policy, search_grounded,
                            boand_star, compute_f_value)
from planner.heuristics import (MinSumBestCaseHeuristic, MaxSumWorstCaseHeuristic,
                               BlindBestCaseHeuristic, BlindWorstCaseHeuristic)


def path_oracle(edges, costs, root=0):
    """Enumerate all simple paths, then propagate reachable cycle effects.

    Positive costs imply a cheapest path is simple; a repeated vertex makes
    all its cycle's descendants unbounded. No shortest/topological algorithm
    or planner bound machinery is used here.
    """
    best, worst, loopy = {}, {}, set()
    todo = [(root, (), 0)]
    while todo:
        state, path, cost = todo.pop()
        if state in path:
            loopy.update(path[path.index(state):])
            continue
        best[state] = min(best.get(state, math.inf), cost)
        worst[state] = max(worst.get(state, 0), cost)
        for child in edges.get(state, ()):
            todo.append((child, path + (state,), cost + costs[state]))
    todo = list(loopy)
    for state in todo:
        for child in edges.get(state, ()):
            if child not in loopy:
                loopy.add(child)
                todo.append(child)
    worst.update(dict.fromkeys(loopy, math.inf))
    return best, worst


def graph_policy(edges, costs):
    operators = [SimpleNamespace(name=f'a{s}') for s in costs]
    base = SimpleNamespace(operators=operators, initial_state=0,
                           goal_reached=lambda _: False)
    task = WeightedTask(base, {f'a{s}': c for s, c in costs.items()})
    task.policy_outcomes = lambda state, action: set(edges.get(state, ()))
    policy = Policy({s: (f'a{s}', ()) for s in edges}, set(), set(), cycle_cost=math.inf)
    update_g_brute(policy, task)
    return policy, task


def grounded(actions, goals=(4,), initial=0):
    """actions maps source to (name, all outcome destinations, cost) lists."""
    states = {initial, *goals, *actions}
    for alternatives in actions.values():
        states.update(t for _, targets, _ in alternatives for t in targets)
    label = lambda s: f'(s{s})'
    operators, costs = [], {}
    for state, alternatives in actions.items():
        for name, targets, cost in alternatives:
            key = f'({name})'
            costs[key] = cost
            for i, target in enumerate(targets):
                operators.append(Operator(f'({name}_detdup_{i})', {label(state)},
                                          {label(target)}, {label(state)}))
    # Multiple terminal facts can be represented by one shared goal atom.
    for op in operators:
        if any(label(g) in op.add_effects for g in goals):
            op.add_effects = op.add_effects | {'(goal)'}
    initial_facts = {label(initial)} | ({'(goal)'} if initial in goals else set())
    base = Task('weighted', set(map(label, states)) | {'(goal)'},
                frozenset(initial_facts), frozenset({'(goal)'}), operators)
    return WeightedTask(base, costs)


class WeightedGraphTests(unittest.TestCase):
    def assert_oracle(self, edges, costs):
        policy, task = graph_policy(edges, costs)
        best, worst = path_oracle(edges, costs)
        self.assertEqual(policy.best_costs, best)
        self.assertEqual(policy.worst_costs, worst)
        self.assertEqual(policy.cyclic, math.inf in worst.values())
        return policy, task

    def test_shorter_route_costs_more_and_shared_decision(self):
        edges = {0: [1, 2], 1: [4], 2: [3], 3: [4], 4: [5]}
        policy, _ = self.assert_oracle(edges, {0: 1, 1: 10, 2: F(1, 4), 3: F(1, 4), 4: 2})
        self.assertEqual((policy.get_best_g(4), policy.get_worst_g(4)), (F(3, 2), 11))
        self.assertEqual((policy.get_best_g(5), policy.get_worst_g(5)), (F(7, 2), 13))
        self.assertEqual(len([s for s in policy.strategy if s == 4]), 1)

    def test_large_finite_costs_and_exact_unbounded_values(self):
        p, _ = self.assert_oracle({0: [1], 1: [2]}, {0: 999999, 1: 1000001})
        self.assertEqual(p.get_worst_g(2), 2000000)
        self.assertFalse(p.cyclic)
        huge = 10 ** 400
        p, _ = self.assert_oracle({0: [1], 1: [1, 2]}, {0: huge, 1: huge})
        self.assertEqual(p.get_best_g(2), 2 * huge)
        self.assertEqual(p.get_worst_g(2), math.inf)

    def test_cycles_and_independent_finite_branch(self):
        for edges in ({0: [1, 3], 1: [1, 2]},
                      {0: [1, 3], 1: [2], 2: [1, 4]},
                      {0: [1], 1: [0, 2]}):
            self.assert_oracle(edges, {s: F(s + 1, 3) for s in edges})

    def test_random_small_graphs_against_simple_path_oracle(self):
        rng = random.Random(72)
        for _ in range(250):
            size = rng.randrange(2, 8)
            edges = {s: [s+1] + [t for t in range(size) if t != s+1 and rng.random() < .18]
                     for s in range(size-1)}
            self.assert_oracle(edges, {s: F(rng.randrange(1, 50), rng.randrange(1, 9)) for s in edges})

    def test_extensions_merges_cycles_root_edges_and_sibling_isolation(self):
        rng = random.Random(73)
        for _ in range(100):
            size = rng.randrange(3, 9)
            edges = {}
            costs = {s: F(rng.randrange(1, 30), 4) for s in range(size-1)}
            parent, task = graph_policy(edges, costs)
            for state in range(size-1):
                children = {state+1} | {t for t in range(size) if rng.random() < .2}
                old_best, old_worst = parent.best_costs.copy(), parent.worst_costs.copy()
                # Outcome oracle must follow the actual copied strategy's ops.
                del task.policy_outcomes
                ops = [SimpleNamespace(apply=lambda _, child=t: child) for t in children]
                child = extend_policy(parent, state, f'a{state}', ops, children, task)
                edges[state] = children
                expected = path_oracle(edges, costs)
                self.assertEqual((child.best_costs, child.worst_costs), expected)
                eager = child.copy()
                update_g_brute(eager, task)
                self.assertEqual((eager.best_costs, eager.worst_costs), expected)
                self.assertEqual((parent.best_costs, parent.worst_costs), (old_best, old_worst))
                # An alternative sibling must not inherit the new cycle/merge.
                sibling = extend_policy(parent, state, f'a{state}',
                                        [SimpleNamespace(apply=lambda _: size)], {size}, task)
                sibling_edges = {s: ts for s, ts in edges.items() if s != state}
                sibling_edges[state] = {size}
                self.assertEqual((sibling.best_costs, sibling.worst_costs), path_oracle(sibling_edges, costs))
                parent = child
                task.policy_outcomes = lambda *_: ()  # deleted on next iteration

    def test_dominated_merge_recomputes_conservatively(self):
        edges = {0: [1, 2, 5], 1: [3], 3: [4], 4: [5]}
        costs = {s: 1 for s in (*edges, 2)}
        p, task = graph_policy(edges, costs)
        del task.policy_outcomes
        # Reconstruct operators because graph_policy used a separate outcome callback.
        for s in p.strategy:
            p.strategy[s] = (f'a{s}', [SimpleNamespace(apply=lambda _, t=t: t) for t in edges[s]])
        child = extend_policy(p, 2, 'a2', [SimpleNamespace(apply=lambda _: 5)], {5}, task)
        self.assertEqual((child.best_costs, child.worst_costs), (p.best_costs, p.worst_costs))


class WeightedInterfaceTests(unittest.TestCase):
    def test_invalid_assignments(self):
        base = SimpleNamespace(operators=[SimpleNamespace(name='a_detdup_0'), SimpleNamespace(name='a_detdup_1')])
        for value in (0, -1, -0.5, math.nan, math.inf, -math.inf, True, '2', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                WeightedTask(base, {'a': value})
        for costs in ({}, {'a': 1, 'a_detdup_0': 2}, {'a_detdup_0': 1, 'a_detdup_1': 2}):
            with self.assertRaises(ValueError):
                WeightedTask(base, costs)
        task = WeightedTask(base, {'a': .1})
        self.assertEqual(task.execution_cost('a'), F(.1))
        with self.assertRaises(TypeError):
            task.action_costs['a'] = 3

    def test_unsupported_guidance_and_backends_fail_explicitly(self):
        from planner.backends.downward import boolean_sas
        task = grounded({0: [('go', [4], .5)]})
        with self.assertRaisesRegex(ValueError, 'weighted'):
            boolean_sas(task)
        for options in ({'use_cp_heuristic': 'hmax'}, {'use_cp_heuristic': 'lmcut'},
                        {'backend': 'downward-direct'}, {'backend': 'pyperplan'},
                        {'use_size_heuristic': 'Delta'}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                search_grounded(task, '/unused', **options)
        with self.assertRaises(ValueError):
            search_grounded(task.task, '/unused')
        with self.assertRaises(ValueError):
            WeightedTask(task, task.action_costs)
        with self.assertRaises(ValueError):
            WeightedTask(SimpleNamespace(backend_provenance={}, operators=[]), {})

    def test_pddl_costs_rejected_before_backend_compilation(self):
        for text in ('(define (domain d) (:requirements :action-costs))',
                     '(define (domain d) (:functions (total-cost)))',
                     '(define (problem p) (:metric minimize (total-cost)))',
                     '(increase (total-cost) 3)'):
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp, 'd.pddl'); p.write_text(text)
                with patch('planner.search.parse_domain') as parse, self.assertRaisesRegex(ValueError, 'PDDL costs'):
                    boand_star(str(p), str(p), tmp)
                parse.assert_not_called()


class WeightedSearchTests(unittest.TestCase):
    def run_search(self, task, expected, **options):
        with tempfile.TemporaryDirectory() as tmp:
            with patch('planner.search.hMaxHeuristic', side_effect=AssertionError('unit heuristic used')), \
                    patch('planner.search.LmCutHeuristic', side_effect=AssertionError('unit heuristic used')):
                policies = search_grounded(task, tmp, **options)
            actual = set()
            for p in policies:
                best, worst = path_oracle(
                    {s: {op.apply(s) for op in action[1]} for s, action in p.strategy.items()},
                    {s: task.execution_cost(a[0]) for s, a in p.strategy.items()}, task.initial_state)
                goals = set(best) & p.goal_states
                pair = min(best[g] for g in goals), max(worst[g] for g in goals)
                actual.add(pair)
                # Original PDDL-style policy serialization and independent graph replay.
                replay = validate_policy(task, {s: a[0] for s, a in p.strategy.items()})
                self.assertEqual((replay['best'], replay['worst']), pair)
            rows = read_stats(Path(tmp, 'grounded.stats'))
            self.assertEqual({(r['best'], r['worst']) for r in rows[:-1]}, actual)
            for file, row in zip(sorted(Path(tmp).glob('*.boand.*.out')), rows):
                replay = validate_policy(task, parse_policy(file))
                self.assertEqual((replay['best'], replay['worst']), (row['best'], row['worst']))
            self.assertEqual(rows[-1]['best'], -1)
            meta = json.loads(Path(tmp, 'grounded.backend.json').read_text())
            self.assertEqual(meta['cost_model']['version'], 'positive-execution-v1')
            self.assertEqual(actual, set(expected))
            return rows

    def test_acyclic_tradeoff_front_and_all_queue_modes(self):
        task = grounded({0: [('risky', [4, 1], F(1, 4)), ('safe', [4], 2)],
                         1: [('finish', [4], 3)]})
        for metric, front in [('bw', [(F(1, 4), F(13, 4)), (2, 2)]),
                              ('wb', [(F(1, 4), F(13, 4)), (2, 2)]),
                              ('b', [(F(1, 4), F(13, 4))]), ('w', [(2, 2)])]:
            for selector in ('random', 'bounds', 'best', 'largestg'):
                self.run_search(task, front, use_metric=metric, use_selector=selector)

    def test_cycle_is_admitted_and_cannot_collide_with_large_finite_cost(self):
        task = grounded({0: [('retry', [0, 4], F(1, 2)), ('safe', [4], 2000000)]})
        for metric in ('bw', 'wb'):
            for best, worst in (('Blind', 'Blind'), ('MinSum', 'MaxSum'), ('SumMin', 'MaxSum')):
                self.run_search(task, [(F(1, 2), math.inf), (2000000, 2000000)],
                                use_metric=metric, use_best_case_heuristic=best,
                                use_worst_case_heuristic=worst)

    def test_only_cyclic_solution_is_not_pruned_by_infinite_incumbent(self):
        for metric in ('b', 'w', 'bw', 'wb'):
            self.run_search(grounded({0: [('retry', [0, 4], 999999)]}),
                            [(999999, math.inf)], use_metric=metric)

    def test_deadlock_and_unreachable_goal_are_not_solutions(self):
        self.run_search(grounded({0: [('loop', [0], .5)]}), [])
        self.run_search(grounded({0: [('bad', [4, 1], .5)]}), [])

    def test_empty_policy_and_deterministic_reduction(self):
        rows = self.run_search(grounded({}, initial=4), [(0, 0)])
        self.assertEqual((rows[0]['expansions'], rows[0]['generations']), (0, 0))
        self.run_search(grounded({0: [('fast', [4], 10), ('slow', [1], .25)],
                                  1: [('finish', [4], .25)]}), [(F(1, 2), F(1, 2))])

    def test_float_values_are_exact_and_sums_do_not_overflow(self):
        value = F(.1)
        self.run_search(grounded({0: [('go', [1], .1)], 1: [('finish', [4], .1)]}),
                        [(2 * value, 2 * value)])
        huge = 10 ** 400
        self.run_search(grounded({0: [('go', [1], huge)], 1: [('finish', [4], huge)]}),
                        [(2 * huge, 2 * huge)])
        self.run_search(grounded({0: [('go', [0, 1], huge)], 1: [('finish', [4], huge)]}),
                        [(2 * huge, math.inf)])

    def test_random_small_policy_fronts_by_complete_stationary_enumeration(self):
        rng = random.Random(127)
        for _ in range(35):
            actions = {}
            for state in range(4):
                actions[state] = [(f'a{state}_{i}', sorted({rng.randrange(5), rng.randrange(5)}),
                                   F(rng.randrange(1, 20), rng.randrange(1, 5))) for i in range(2)]
            # Enumerate every stationary decision map, including improper maps.
            pairs = set()
            for choices in product(*(actions[s] for s in range(4))):
                edges = {s: choice[1] for s, choice in enumerate(choices)}
                costs = {s: choice[2] for s, choice in enumerate(choices)}
                best, worst = path_oracle(edges, costs)
                if 4 not in best:
                    continue
                # Independent properness oracle: enumerate paths from each
                # reachable state to a goal, rather than planner reverse reachability.
                if any(4 not in path_oracle(edges, costs, root=s)[0] for s in best):
                    continue
                pairs.add((best[4], worst[4]))
            front = {p for p in pairs if not any(q != p and q[0] <= p[0] and q[1] <= p[1]
                                               for q in pairs)}
            for metric in ('bw', 'wb'):
                self.run_search(grounded(actions), front, use_metric=metric)

    def test_joint_and_separate_bounds_use_weighted_unbounded_value(self):
        p, task = graph_policy({0: [0, 1, 2]}, {0: F(1, 2)})
        p.goal_states = {1}; p.pending = {2}
        h = lambda node: 0
        self.assertEqual(compute_f_value(p, task, h)[:2], (F(1, 2), math.inf))
        for cls, expected in ((MinSumBestCaseHeuristic, F(1, 2)),
                              (MaxSumWorstCaseHeuristic, math.inf),
                              (BlindBestCaseHeuristic, F(1, 2)),
                              (BlindWorstCaseHeuristic, math.inf)):
            self.assertEqual(cls(h).get_f_value(p), expected)


if __name__ == '__main__':
    unittest.main()
