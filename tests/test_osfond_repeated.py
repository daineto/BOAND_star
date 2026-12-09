"""Repeated constrained fronts against exhaustive original stationary policies."""
from fractions import Fraction as F
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from planner.osfond import RobustQuery, project_policy, repeated_constrained_search, search
from planner.osfond.repeated import _make_heuristic, _search
from tests.test_osfond_compilation import make_task, original_oracle
from tests.test_osfond_search import enumerated_policies, dominates
from tests.test_osfond_parsing import DOMAIN, PROBLEM


class RepeatedConstrainedTests(unittest.TestCase):
    def test_rounds_reuse_the_same_budget_sensitive_heuristic_cache(self):
        for heuristic in ('hmax', 'utility-sum', 'andor', 'andor-adaptive'):
            with patch('planner.osfond.repeated._make_heuristic', wraps=_make_heuristic) as factory:
                result = repeated_constrained_search(self.three_points(), RobustQuery(1), heuristic=heuristic)
            self.assertEqual(factory.call_count, 1)
            key = ('adaptive_estimates' if heuristic == 'andor-adaptive' else
                   'lookahead_state_budget_depth' if heuristic == 'andor' else 'state_budget')
            snapshots = [r['heuristic_cache'][key] for r in result.rounds]
            self.assertGreater(snapshots[-1]['hits'], snapshots[0]['hits'])
            self.assertTrue(all(a['misses'] <= b['misses'] for a, b in zip(snapshots, snapshots[1:])))
            self.assertEqual(result.heuristic_cache[key], snapshots[-1])

    def check_front(self, task, budget, **options):
        feasible = {v for v in enumerated_policies(task) if v[1] <= budget}
        projected = {v[2:] for v in feasible}
        expected = {p for p in projected if not any(dominates(q, p) for q in projected)}
        result = repeated_constrained_search(task, RobustQuery(budget), **options)
        self.assertTrue(result.complete)
        self.assertEqual(result.algorithm, 'repeated-constrained-v1')
        self.assertEqual({s.evaluation.vector[2:] for s in result.answers}, expected)
        self.assertEqual(len(result.answers), len(expected))
        self.assertEqual(len(result.rounds), len(expected) + 1)
        self.assertEqual(result.rounds[-1]['status'], 'infeasible')
        previous = None
        for answer, record in zip(result.answers, result.rounds):
            e = answer.evaluation
            independent = original_oracle(task, project_policy(answer.strategy))
            self.assertEqual(independent, (e.c_min, e.c_max, e.u_min, e.u_max))
            self.assertFalse(any(dominates(v, e.vector) for v in feasible))
            self.assertEqual(record['loss_min_lt'], None if previous is None else str(previous))
            if previous is not None:
                self.assertLess(e.loss_min, previous)
            previous = e.loss_min
        joint = search(task, RobustQuery(budget), **options)
        self.assertEqual([s.evaluation.vector for s in result.answers],
                         [s.evaluation.vector for s in joint.answers])
        self.assertEqual(result.counters['scalar_calls'], len(result.rounds))
        self.assertEqual(result.counters['expansions'], sum(r['counters']['expansions'] for r in result.rounds))
        self.assertEqual(result.counters['max_open'], max(r['counters']['max_open'] for r in result.rounds))
        return result

    def three_points(self, scale=1):
        # (1,7) is nondominated but below the segment joining (0,10) and (4,4):
        # positive weighted-sum utility optimization cannot select it uniquely.
        return make_task({0: [('risky', [1, 2], 1), ('middle', [3, 4], 1), ('safe', [5], 1)]},
                         {0: 0, 1: 0, 2: 10*scale, 3: scale, 4: 7*scale, 5: 4*scale})

    def test_unsupported_middle_point_and_exact_fractional_thresholds(self):
        for scale in (1, F(1, 1000003)):
            for heuristic in ('blind', 'hmax', 'utility-sum', 'andor', 'andor-adaptive'):
                result = self.check_front(self.three_points(scale), 1, heuristic=heuristic)
                self.assertEqual([(s.evaluation.u_min, s.evaluation.u_max) for s in result.answers],
                                 [(4*scale, 4*scale), (scale, 7*scale), (0, 10*scale)])

    def test_dominated_representatives_duplicates_and_shared_budget_states(self):
        archived = make_task({0: [('cheap', [1, 2], 1), ('expensive', [1, 2], 2)],
                              1: [('upgrade', [3], 5)]}, {0: 0, 1: 10, 2: 100, 3: 10})
        shared = make_task({0: [('split', [1, 2], 1)], 1: [('short', [3], 1)],
                            2: [('long', [3], 4)], 3: [('gain', [4], 2)]},
                           {0: 0, 1: 0, 2: 0, 3: 10, 4: 100})
        for heuristic in ('blind', 'hmax', 'utility-sum', 'andor', 'andor-adaptive'):
            result = self.check_front(archived, 10, heuristic=heuristic)
            self.assertEqual(result.answers[0].evaluation.vector, (1, 1, 90, 0))
            for budget in (6, 7):
                self.check_front(shared, budget, heuristic=heuristic)

    def test_zero_budget_cycles_and_large_utilities(self):
        huge = 10 ** 400
        for heuristic in ('blind', 'hmax', 'utility-sum', 'andor', 'andor-adaptive'):
            task = make_task({0: [('retry', [0, 1], F(1, 3))]}, {0: 0, 1: huge})
            for budget in (0, 1):
                result = self.check_front(task, budget, heuristic=heuristic)
                self.assertEqual(result.answers[0].evaluation.vector, (0, 0, huge, huge))

    def test_random_complete_fronts_with_all_heuristics_and_depths(self):
        rng = random.Random(2914)
        for _ in range(25):
            task = make_task({s: [(f'a{s}_{i}', sorted({rng.randrange(4), rng.randrange(4)}),
                                   F(rng.randrange(1, 7), 2)) for i in range(2)] for s in range(4)},
                             {s: F(rng.randrange(20), 3) for s in range(4)})
            budget = F(rng.randrange(9), 2)
            for heuristic in ('blind', 'hmax', 'utility-sum', 'andor-adaptive'):
                self.check_front(task, budget, heuristic=heuristic)
            for depth in (0, 1, 2, 3):
                self.check_front(task, budget, heuristic='andor', lookahead_depth=depth)

    def test_expansion_allowance_is_global_and_keeps_only_certified_points(self):
        task = self.three_points()
        reference = repeated_constrained_search(task, RobustQuery(1))
        cap = reference.rounds[0]['counters']['expansions']
        limited = repeated_constrained_search(task, RobustQuery(1), max_expansions=cap)
        self.assertFalse(limited.complete)
        self.assertEqual(len(limited.answers), 1)
        self.assertEqual(limited.answers[0].evaluation.vector, reference.answers[0].evaluation.vector)
        self.assertLessEqual(limited.counters['expansions'], cap)
        self.assertEqual(limited.rounds[-1]['status'], 'incomplete')
        complete = repeated_constrained_search(task, RobustQuery(1),
                                               max_expansions=reference.counters['expansions'])
        self.assertTrue(complete.complete)

    def test_timeout_allowance_is_global_and_final_certificate_is_required(self):
        task = self.three_points()
        clock = SimpleNamespace(monotonic=Mock(side_effect=[0, 0, 1, 4, 5, 11, 11]),
                                perf_counter=time.perf_counter)
        with patch('planner.osfond.repeated.time', clock), \
                patch('planner.osfond.repeated._search', wraps=_search) as calls:
            result = repeated_constrained_search(task, RobustQuery(1), timeout=10)
        self.assertFalse(result.complete)
        self.assertEqual(len(result.answers), 2)
        self.assertEqual([call.kwargs['timeout'] for call in calls.call_args_list], [10, 6])
        for heuristic in ('blind', 'andor'):
            result = repeated_constrained_search(task, RobustQuery(1), heuristic=heuristic, timeout=0)
            self.assertFalse(result.complete)
            self.assertEqual(result.rounds, [])
        with self.assertRaises(ValueError):
            repeated_constrained_search(task, RobustQuery(1, ('umin',)))

    def test_cli_records_rounds_replays_and_reports_incompleteness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            domain, problem = root/'domain.pddl', root/'problem.pddl'
            domain.write_text(DOMAIN); problem.write_text(PROBLEM)
            for index, flags in enumerate(([], ['--timeout', '0'])):
                output = root/f'{index}.json'
                result = subprocess.run([sys.executable, '-m', 'planner.osfond', str(domain), str(problem),
                                         '--algorithm', 'repeated', '--heuristic', 'andor',
                                         '--output', str(output), *flags], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0 if index == 0 else 2, result.stderr)
                record = json.loads(output.read_text())
                self.assertEqual(record['algorithm'], 'repeated-constrained-v1')
                self.assertEqual(record['complete'], index == 0)
                if index == 0:
                    self.assertTrue(record['answers'][0]['replayed'])
                    self.assertEqual(record['rounds'][-1]['status'], 'infeasible')
                    self.assertEqual(record['counters']['scalar_calls'], 2)


if __name__ == '__main__':
    unittest.main()
