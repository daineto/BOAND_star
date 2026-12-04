"""Restricted PDDL costs/utilities, transition preservation and CLI replay."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from analysis.osfond_replay import replay_policy
from planner.backends.downward import ROOT
from planner.osfond import RobustQuery, search, project_policy
from planner.osfond.parsing import prepare, load_pddl_task


DOMAIN = '''(define (domain tiny)
 (:requirements :strips :non-deterministic :action-costs)
 (:predicates (start) (low) (high) (static))
 (:functions (total-cost))
 (:action choose :parameters () :precondition (start)
  :effect (and (oneof (and (low) (not (start))) (and (high) (not (start))))
               (increase (total-cost) 0.5))))'''
PROBLEM = '''(define (problem p) (:domain tiny)
 (:init (start) (static) (= (total-cost) 0))
 (:utility (= (low) 10) (= (high) 100) (= (static) 3))
 (:bound 0.5))'''


class PDDLAdapterTests(unittest.TestCase):
    def load(self, domain=DOMAIN, problem=PROBLEM, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            d, p = Path(tmp, 'd.pddl'), Path(tmp, 'p.pddl')
            d.write_text(domain); p.write_text(problem)
            return load_pddl_task(d, p, **kwargs)

    def test_fractional_cost_static_utility_and_original_outcome_group(self):
        task, bound = self.load()
        self.assertEqual(bound, F(1, 2))
        self.assertEqual(task.original.execution_cost('(choose)'), F(1, 2))
        self.assertIn('(static)', task.initial_state)
        self.assertEqual(len(task.actions(task.initial_state)[0].successors), 2)
        for heuristic in ('blind', 'hmax'):
            result = search(task, RobustQuery(bound), heuristic=heuristic)
            self.assertTrue(result.complete)
            self.assertEqual(len(result.answers), 1)
            answer = result.answers[0]
            e = answer.evaluation
            self.assertEqual((e.c_min, e.c_max, e.u_min, e.u_max), (F(1, 2), F(1, 2), 13, 103))
            self.assertEqual(replay_policy(task, project_policy(answer.strategy)),
                             (F(1, 2), F(1, 2), 13, 103))

    def test_negative_utility_literals_are_terminal_assignments(self):
        problem = PROBLEM.replace('(= (static) 3)', '(= (static) 3) (= (not (low)) 4)')
        task, bound = self.load(problem=problem)
        result = search(task, RobustQuery(bound), heuristic='hmax')
        e = result.answers[0].evaluation
        self.assertEqual((e.u_min, e.u_max), (13, 107))

    def test_costs_inside_outcomes_and_missing_annotations(self):
        domain = DOMAIN.replace('(low) (not (start))', '(low) (not (start)) (increase (total-cost) 0.5)')
        with self.assertRaisesRegex(ValueError, 'Outcome-dependent'):
            prepare(domain, PROBLEM)
        domain = DOMAIN.replace('(increase (total-cost) 0.5)', '')
        with self.assertRaisesRegex(ValueError, 'strictly positive'):
            prepare(domain, PROBLEM)
        # A common outer cost plus equal zero logical branch costs is accepted.
        self.assertEqual(prepare(DOMAIN, PROBLEM)[2], {'choose': F(1, 2)})

    def test_noop_outcome_and_plain_pddl_unit_mode(self):
        domain = DOMAIN.replace('(and (low) (not (start)))', '(and)')
        task, bound = self.load(domain=domain)
        outcomes = task.actions(task.initial_state)[0].successors
        self.assertIn(task.initial_state, outcomes)
        result = search(task, RobustQuery(bound), heuristic='hmax')
        self.assertEqual(result.answers[0].evaluation.c_max, 0)  # Only stop fits a robust budget.
        unit_domain = DOMAIN.replace(':action-costs', '').replace('(:functions (total-cost))', '')
        unit_domain = unit_domain.replace('(increase (total-cost) 0.5)', '')
        unit_problem = PROBLEM.replace('(= (total-cost) 0)', '')
        task, _ = self.load(unit_domain, unit_problem)
        self.assertEqual(task.original.execution_cost('(choose)'), 1)

    def test_parameters_and_negative_preconditions(self):
        domain = '''(define (domain typed) (:requirements :strips :typing :negative-preconditions :action-costs)
        (:types item) (:predicates (ready ?x - item) (got ?x - item)) (:functions (total-cost))
        (:action gain :parameters (?x - item) :precondition (and (ready ?x) (not (got ?x)))
         :effect (and (got ?x) (increase (total-cost) 2))))'''
        problem = '''(define (problem p) (:domain typed) (:objects x y - item)
        (:init (ready x) (ready y) (= (total-cost) 0)) (:bound 2)
        (:utility (= (got x) 10) (= (got y) 5)))'''
        task, bound = self.load(domain, problem)
        result = search(task, RobustQuery(bound), heuristic='hmax')
        self.assertEqual(result.answers[0].evaluation.u_min, 10)
        self.assertEqual(set(task.original.action_costs), {'(gain x)', '(gain y)'})

    def test_empty_original_model_and_identity_name_collision(self):
        domain = '(define (domain tiny) (:requirements :strips) (:predicates (osfond-adapter-identity)))'
        problem = '(define (problem p) (:domain tiny) (:init) (:bound 0))'
        task, bound = self.load(domain, problem)
        result = search(task, RobustQuery(bound), heuristic='hmax')
        self.assertEqual(result.answers[0].evaluation.vector, (0, 0, 0, 0))
        self.assertIn('(osfond-adapter-identity-fresh)', task.initial_state)

    def test_unsupported_numeric_and_ambiguous_inputs_fail_explicitly(self):
        cases = [
            (DOMAIN.replace('0.5', '0'), PROBLEM),
            (DOMAIN.replace('0.5', '-1'), PROBLEM),
            (DOMAIN.replace('0.5', '(weight)'), PROBLEM),
            (DOMAIN.replace('(total-cost))', '(total-cost) (weight))'), PROBLEM),
            (DOMAIN, PROBLEM.replace('(total-cost) 0', '(total-cost) 1')),
            (DOMAIN, PROBLEM.replace('(:bound 0.5)', '(:bound 0.5) (:bound 1)')),
            (DOMAIN, PROBLEM.replace('(= (low) 10)', '(= (low) 10) (= (low) 20)')),
            (DOMAIN, PROBLEM.replace('(= (low) 10)', '(= (unknown) 10)')),
            (DOMAIN, PROBLEM.replace('(= (low) 10)', '(= (low missing-object) 10)')),
            (DOMAIN, PROBLEM.replace('(:bound 0.5)', '(:bound 0.5) (:goal (high))')),
            (DOMAIN.replace(':precondition (start)', ':precondition (> (total-cost) 1)'), PROBLEM),
            (DOMAIN.replace('(and (low) (not (start)))', '(when (start) (low))'), PROBLEM),
        ]
        for domain, problem in cases:
            with self.subTest(domain=domain, problem=problem), self.assertRaises(ValueError):
                prepare(domain, problem)

    def test_input_hashes_preserve_windows_line_endings(self):
        with tempfile.TemporaryDirectory() as tmp:
            d, p = Path(tmp, 'd.pddl'), Path(tmp, 'p.pddl')
            payload = DOMAIN.replace('\n', '\r\n').encode()
            d.write_bytes(payload); p.write_text(PROBLEM)
            task, _ = load_pddl_task(d, p)
            self.assertEqual(task.input_provenance['domain_sha256'], hashlib.sha256(payload).hexdigest())

    @unittest.skipUnless((ROOT/'outputs/fast-downward/build/search/_downward_native.so').is_file(),
                         'Build pinned native dependency for direct-grounder comparison')
    def test_native_grounder_matches_original_semantic_transitions_and_fronts(self):
        legacy, bound = self.load()
        direct, _ = self.load(backend='downward-direct')
        self.assertEqual(direct.input_provenance['translation']['revision'],
                         '7ea2755269ff9398279b30f5c848e32ba6047c9c')
        for task in (legacy, direct):
            self.assertIn('(static)', task.initial_state)
            outcomes = task.actions(task.initial_state)[0].successors
            self.assertEqual({frozenset(s & {'(start)', '(low)', '(high)', '(static)'}) for s in outcomes},
                             {frozenset({'(low)', '(static)'}), frozenset({'(high)', '(static)'})})
            e = search(task, RobustQuery(bound), heuristic='hmax').answers[0].evaluation
            self.assertEqual((e.c_min, e.c_max, e.u_min, e.u_max), (F(1, 2), F(1, 2), 13, 103))


class OSFONDCLITests(unittest.TestCase):
    def test_cli_writes_exact_replayed_results_and_marks_limits_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d, p = root/'domain.pddl', root/'problem.pddl'
            d.write_text(DOMAIN); p.write_text(PROBLEM)
            cases = ((['--heuristic', 'hmax'], 0, True),
                     (['--heuristic', 'utility-sum'], 0, True),
                     (['--heuristic', 'andor', '--lookahead-depth', '1'], 0, True),
                     (['--heuristic', 'andor', '--timeout', '0'], 2, False),
                     (['--max-expansions', '0'], 2, False))
            for index, (flags, expected_code, complete) in enumerate(cases):
                output = root/f'{index}.json'
                result = subprocess.run([sys.executable, '-m', 'planner.osfond', str(d), str(p),
                                          '--output', str(output), *flags], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected_code, result.stderr)
                record = json.loads(output.read_text())
                self.assertEqual(record['complete'], complete)
                self.assertEqual(record['budget'], '1/2')
                self.assertIn('parsing_compilation_grounding_seconds', record['timings'])
                self.assertEqual(record['loss_bounds_version'], 'separate-suffix-loss-v1')
                if 'andor' in flags:
                    self.assertEqual(record['heuristic'], 'andor-utility-loss-v1')
                    self.assertEqual(record['lookahead_depth'], 1 if complete else 2)
                    self.assertIn('lookahead_state_budget_depth', record['heuristic_cache'])
                if complete:
                    answer = record['answers'][0]
                    self.assertTrue(answer['replayed'])
                    self.assertEqual((answer['c_min'], answer['c_max'], answer['u_min'], answer['u_max']),
                                     ('1/2', '1/2', '13', '103'))
                again = subprocess.run([sys.executable, '-m', 'planner.osfond', str(d), str(p),
                                         '--output', str(output)], capture_output=True, text=True)
                self.assertNotEqual(again.returncode, 0)
                self.assertIn('already exists', again.stderr)


if __name__ == '__main__':
    unittest.main()
