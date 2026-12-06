"""Construction rules, outcome equivalence, exact budgets and analysis gates."""
from collections import defaultdict, deque
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest

from analysis.osfond_calibration import summarize
from campaigns.osfond_construction_pilot.freeze import ROOT, budgets
from experiment_support.osfond_calibration import manifest
from planner.backends.grounding import ground_compiled_pddl
from planner.costs import action_name
from planner.osfond.construction import (goal_literals, nondeterministic_domain,
                                       oversubscription_problem, utility_assignment)
from planner.osfond.parsing import load_pddl_task
from planner.reference_pddl import prepare, parse


class AssignmentTests(unittest.TestCase):
    def test_goal_precedence_exact_fraction_and_order_independence(self):
        facts = [f'(p o{i})' for i in range(101)]
        first, record = utility_assignment(['(p o0)'], facts, 'test/p1', 0)
        again, _ = utility_assignment(['(p o0)'], reversed(facts), 'test/p1', 0)
        self.assertEqual(first, again)
        self.assertEqual(first['(p o0)'], 10)
        self.assertEqual(record['eligible_count'], 100)
        self.assertEqual(record['sampled_count'], 5)
        self.assertTrue(all(1 <= v <= 5 for f,v in first.items() if f != '(p o0)'))
        other,_ = utility_assignment(['(p o0)'], facts, 'test/p1', 1)
        self.assertNotEqual(first, other)

    def test_negative_goals_and_no_forced_sample_minimum(self):
        actual, record = utility_assignment(['(not (p a))'], ['(p a)','(p b)'], 'test', 0)
        self.assertEqual(actual, {'(not (p a))':10})
        self.assertEqual(record['eligible_count'], 1)
        self.assertEqual(record['sampled_count'], 0)
        self.assertEqual(goal_literals(['and',['p','a'],['not',['p','b']]]),['(p a)','(not (p b))'])

    def test_floor_rounding_deduplication_and_explicit_controls(self):
        self.assertEqual([r['budget'] for r in budgets(1)], [0,1,2,3,4])
        self.assertEqual(budgets(1)[1]['labels'], ['1','3/2'])
        self.assertEqual([r['budget'] for r in budgets(3)], [1,3,4,6,9,12])
        for value in (0, None):
            self.assertEqual([r['budget'] for r in budgets(value)], [0,1,2,4,8,16])
            self.assertTrue(all(r['labels'][0].startswith('absolute:') for r in budgets(value)))


class TransitionTests(unittest.TestCase):
    def test_unrolled_problem_objects_have_valid_domain_declaration_order(self):
        domain = '''(define (domain test) (:requirements :strips :typing)
          (:types obj) (:predicates (ready ?x - obj) (done))
          (:action finish :parameters () :precondition (forall (?x - obj) (ready ?x))
          :effect (done)))'''
        problem = '''(define (problem p) (:domain test) (:objects a b - obj)
          (:init (ready a) (ready b)) (:goal (done)))'''
        d,p,metadata = prepare(domain,problem)
        restored = nondeterministic_domain(d,metadata['outcomes'],metadata['inequality_predicate'])
        soft = oversubscription_problem(p,{'(done)':10},'soft')
        sections = [s[0] for s in parse(restored)[1:]]
        self.assertLess(sections.index(':requirements'),sections.index(':constants'))
        with tempfile.TemporaryDirectory() as tmp:
            df,pf = Path(tmp)/'d.pddl',Path(tmp)/'p.pddl'
            df.write_text(restored);pf.write_text(soft)
            task,_ = load_pddl_task(df,pf,backend='downward-direct')
            self.assertTrue(task.original.get_successor_states(task.initial_state))

    def test_original_action_outcomes_and_unit_costs_survive_softening(self):
        domain = '''(define (domain test) (:requirements :strips :typing :non-deterministic)
          (:types obj) (:predicates (p ?x - obj) (q ?x - obj) (static))
          (:action act :parameters (?x ?y - obj)
          :precondition (and (not (= ?x ?y)) (not (q ?x)))
          :effect (oneof (and (p ?x) (not (p ?y))) (and))))'''
        problem = '''(define (problem p) (:domain test) (:objects a b - obj)
          (:init (p a) (static)) (:goal (and (p b) (static))))'''
        d,p,metadata = prepare(domain,problem)
        restored = nondeterministic_domain(d,metadata['outcomes'],metadata['inequality_predicate'])
        soft = oversubscription_problem(p,{'(p b)':10,'(static)':10},'soft')
        self.assertEqual(next(s for s in parse(soft)[1:] if s[0] == ':goal'), [':goal',['and']])
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp)/name for name in ('d.pddl','p.pddl','s.pddl','sp.pddl')]
            for path,text in zip(paths,(d,p,restored,soft)):
                path.write_text(text)
            reference = ground_compiled_pddl(*paths[:2],direct=True)
            task,bound = load_pddl_task(*paths[2:],backend='downward-direct')
            self.assertIsNone(bound)
            # Ignore static initial facts retained only for terminal utilities.
            dynamic = {f for op in reference.operators for f in op.add_effects | op.del_effects}
            seen = set();todo = deque([(reference.initial_state,task.initial_state)])
            while todo:
                left,right = todo.popleft()
                projection = left & dynamic
                if projection in seen:
                    continue
                seen.add(projection)
                self.assertEqual(projection,right & dynamic)
                def choices(model,state):
                    result = defaultdict(set)
                    for op,child in model.get_successor_states(state):
                        result[action_name(op.name)].add(child & dynamic)
                    return result
                self.assertEqual(choices(reference,left),choices(task.original,right))
                for op,child in reference.get_successor_states(left):
                    candidates = [s for new,s in task.original.get_successor_states(right)
                                  if action_name(new.name) == action_name(op.name) and s & dynamic == child & dynamic]
                    self.assertTrue(candidates)
                    self.assertEqual(task.original.execution_cost(action_name(op.name)),1)
                    todo.append((child,candidates[0]))
            self.assertEqual(task.utility(task.initial_state),10)


class FrozenProtocolTests(unittest.TestCase):
    def test_fixed_selections_assignments_and_jobs(self):
        path = ROOT/'benchmarks/osfond/construction_pilot_v1/selection.json'
        data = json.loads(path.read_text())
        primary = [r for r in data['instances'] if r['seed'] == 0]
        sensitivity = [r for r in data['instances'] if r['seed'] == 1]
        self.assertEqual(len(primary),28);self.assertEqual(len(sensitivity),14)
        self.assertEqual(len({r['domain'] for r in sensitivity}),14)
        self.assertEqual(sum(r['reference']['kind'] == 'zero-control' for r in primary),1)
        self.assertEqual(sum(r['reference']['kind'] == 'unresolved-control' for r in primary),1)
        for row in data['instances']:
            self.assertEqual(row['assignment']['sampled_count'],row['assignment']['eligible_count']//20)
            for goal in row['assignment']['original_goal_literals']:
                self.assertEqual(row['utilities'][goal],10)
            for key in ('domain','problem'):
                from campaigns.osfond_construction_pilot.freeze import sha
                self.assertEqual(sha(ROOT/row[key+'_path']),row[key+'_sha256'])
        full = manifest(data,Path('/RUN'))
        smoke = manifest(data,Path('/RUN'),True)
        self.assertEqual(full['workers'],4);self.assertEqual(full['memory_kb'],6000000)
        self.assertEqual(full['timeout_seconds'],30)
        self.assertEqual(len(smoke['jobs']),5)
        self.assertEqual(len({(r['domain'],r['instance'],r['seed'],r['budget']) for r in full['jobs']}),len(full['jobs']))
        self.assertTrue(all('--budget' in r['command'] for r in full['jobs']))


class AnalysisTests(unittest.TestCase):
    def row(self,budget,points,status='complete'):
        return dict(domain='test',instance='p1',seed=0,profile='primary',budget=budget,
                    points=points,status=status,initial_utility='0',maximum_utility='10')

    def test_limits_are_excluded_from_certified_properties(self):
        rows = [self.row(1,[['1','3']]),self.row(2,[['2','4'],['1','5']]),
                self.row(3,[],status='incomplete')]
        result = summarize(rows)
        self.assertEqual(result['statuses'],{'complete':2,'incomplete':1})
        self.assertEqual(result['completed_properties']['multiple_points'],1)
        self.assertEqual(result['completed_budget_monotonicity_pairs'],1)

    def test_certified_utility_regression_fails(self):
        with self.assertRaises(ValueError):
            summarize([self.row(1,[['2','3']]),self.row(2,[['1','2']])])


if __name__ == '__main__':
    unittest.main()
