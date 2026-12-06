"""Independent tiny hard-goal oracles, compiler semantics and pilot protocol."""
from collections import deque
from itertools import product
import json
import math
from pathlib import Path
import random
import unittest

from analysis.reference_replay import replay
from campaigns.osfond_reference_pilot.freeze import ROOT,sha
from experiment_support.reference_pilot import manifest
from planner.backends.grounding import GroundedTask,GroundedOperator,ground_compiled_pddl
from planner.reference_pddl import parse,prepare,outcomes
from planner.reference_search import classical,minimax


def make_task(edges,goal=3):
    operators=[]
    for state,choices in edges.items():
        for i,children in enumerate(choices):
            for j,child in enumerate(children):
                operators.append(GroundedOperator(f'a{state}_{i}_detdup_{j}',frozenset({f's{state}'}),
                                                   frozenset({f's{child}'}),frozenset({f's{state}'})))
    task=GroundedTask('reference',frozenset(f's{i}' for i in range(4)),frozenset({'s0'}),
                      frozenset({f's{goal}'}),tuple(operators),{})
    def distance(state):
        seen={state};todo=deque([(state,0)])
        while todo:
            s,d=todo.popleft()
            if task.goal_reached(s):return d
            for _,child in task.get_successor_states(s):
                if child not in seen:seen.add(child);todo.append((child,d+1))
        return math.inf
    task.evaluate=distance
    return task


def oracle(edges,goal):
    # Direct integer transitions, no compiled actions/prefix evaluator/hmax.
    best=math.inf
    options=[[None]+list(range(len(edges.get(s,[])))) for s in range(4)]
    for choices in product(*options):
        def worst(s,path):
            if s==goal:return 0
            if s in path or choices[s] is None:return math.inf
            return 1+max(worst(t,path+(s,)) for t in edges[s][choices[s]])
        best=min(best,worst(0,()))
    return best


class ReferenceSearchTests(unittest.TestCase):
    def test_exact_costs_against_independent_stationary_policy_enumeration(self):
        rng=random.Random(2920)
        for _ in range(70):
            edges={s:[sorted({rng.randrange(4),rng.randrange(4)}) for _ in range(2)] for s in range(4)}
            task=make_task(edges)
            expected=oracle(edges,3)
            result=minimax(task)
            self.assertTrue(result['complete'])
            self.assertEqual(result['reference']['cost'] if result['reference'] else math.inf,expected)
            if result['reference']:self.assertEqual(replay(task,result),expected)
            det=classical(task)
            distance=task.evaluate(task.initial_state)
            self.assertEqual(det['reference']['cost'] if det['reference'] else math.inf,distance)
            if det['reference']:self.assertEqual(replay(task,det),distance)

    def test_retry_is_classically_solvable_but_has_no_acyclic_reference(self):
        task=make_task({0:[[0,3]]})
        self.assertEqual(classical(task)['reference']['cost'],1)
        self.assertIsNone(minimax(task)['reference'])
        self.assertTrue(minimax(task)['complete'])

    def test_initial_goals_limits_and_incumbents_are_replayable(self):
        task=make_task({},goal=0)
        for solve in (classical,minimax):
            result=solve(task,expired=lambda:True)
            self.assertTrue(result['optimal']);self.assertEqual(replay(task,result),0)
        task=make_task({0:[[1],[2,3]],1:[[3]],2:[[3]]})
        for solve in (classical,minimax):
            self.assertFalse(solve(task,expired=lambda:True)['complete'])
            self.assertFalse(solve(task,max_expansions=0)['complete'])
            checkpoints=[];result=solve(task,checkpoint=lambda r:checkpoints.append(r))
            self.assertTrue(checkpoints)
            for checkpoint in checkpoints:self.assertIsNotNone(replay(task,checkpoint))
            self.assertTrue(result['optimal'])


DOMAIN='''(define (domain test) (:requirements :strips :typing :non-deterministic)
(:types person - object) (:predicates (ready ?p - person) (done) (other))
(:action finish :parameters (?x ?y - person)
:precondition (and (not (= ?x ?y)) (forall (?p - person) (ready ?p)))
:effect (and (oneof (done) (and)) (oneof (other) (and)))))'''
PROBLEM='''(define (problem p) (:domain test) (:objects a b - person)
(:init (ready a) (ready b)) (:goal (done)))'''


class ReferenceCompilerTests(unittest.TestCase):
    def test_cartesian_outcomes_keep_empty_and_common_effects(self):
        effect=['and',['common'],['oneof',['a'],['b']],['oneof',['c'],['and']]]
        actual={frozenset(tuple(v) for v in group) for group in outcomes(effect)}
        self.assertEqual(actual,{frozenset({('common',),(x,)}|({('c',)} if c else set())) for x in ('a','b') for c in (0,1)})
        domain,problem,metadata=prepare(DOMAIN,PROBLEM)
        self.assertEqual(len(metadata['outcomes']),4)
        self.assertTrue(any(row['effect']==['and'] for row in metadata['outcomes']))
        self.assertNotIn('forall',domain)
        self.assertIn('reference_distinct',domain)
        self.assertIn('(reference_distinct a b)',problem)
        self.assertIn('(reference_distinct b a)',problem)
        self.assertNotIn('(reference_distinct a a)',problem)

    def test_precondition_truth_table_for_forall_and_inequality(self):
        domain,problem,_=prepare(DOMAIN,PROBLEM)
        action=next(s for s in parse(domain) if isinstance(s,list) and s and s[0]==':action')
        pre=action[action.index(':precondition')+1]
        def evaluate(expr,facts,env):
            if expr[0]=='and':return all(evaluate(t,facts,env) for t in expr[1:])
            if expr[0]=='not':return not evaluate(expr[1],facts,env)
            return tuple(env.get(t,t) for t in expr) in facts
        for ready in product((False,True),repeat=2):
            facts={('reference_distinct','a','b'),('reference_distinct','b','a')}
            facts|={('ready',p) for p,value in zip(('a','b'),ready) if value}
            for x,y in product(('a','b'),repeat=2):
                self.assertEqual(evaluate(pre,facts,{'?x':x,'?y':y}),x!=y and all(ready))

    def test_native_transitions_and_refs_after_preprocessing(self):
        import tempfile
        from planner.backends.downward import FactStateTask
        domain,problem,_=prepare(DOMAIN,PROBLEM)
        with tempfile.TemporaryDirectory() as tmp:
            d,p=Path(tmp)/'d.pddl',Path(tmp)/'p.pddl';d.write_text(domain);p.write_text(problem)
            grounded=ground_compiled_pddl(d,p,direct=True)
            native=FactStateTask(grounded)
            self.assertEqual(classical(native)['reference']['cost'],1)
            self.assertIsNone(minimax(native)['reference']) # no-op outcome can repeat forever
            result=classical(native)
            self.assertEqual(replay(grounded,result),1)

    def test_reject_conditional_effects_and_os_annotations(self):
        for d,p in ((DOMAIN.replace('(other)','(when (done) (other))'),PROBLEM),
                    (DOMAIN,PROBLEM[:-1]+'(:bound 10))')):
            with self.assertRaises(ValueError):prepare(d,p)


class ReferenceSelectionTests(unittest.TestCase):
    def test_frozen_sources_ranked_without_solution_filtering_and_jobs_matched(self):
        selection=json.loads((ROOT/'benchmarks/osfond/reference_pilot_v1/selection.json').read_text())
        audit=json.loads((ROOT/'benchmarks/osfond/reference_pilot_v1/source-audit.json').read_text())
        self.assertEqual(audit['numbered_sources'],248)
        self.assertEqual(len(selection['domains']),14)
        self.assertEqual(len(selection['instances']),28)
        for row in selection['instances']:
            for key in ('domain','problem','reference_domain','reference_problem'):
                self.assertEqual(sha((ROOT/row[key+'_path']).read_bytes()),row[key+'_sha256'])
            candidates=sorted((r for r in audit['sources'] if r['domain']==row['domain']),key=lambda r:(r['objects'],r['instance']))
            unique=[];seen=set()
            for r in candidates:
                if r['structural_sha256'] not in seen:unique.append(r);seen.add(r['structural_sha256'])
            index=0 if row['selection_role']=='smallest' else len(unique)//2
            self.assertEqual(row['instance'],unique[index]['instance'])
            if row['domain']=='miner':
                self.assertTrue(all(any(v['original_action']==f'pick-bad-gold-{i}' for v in row['preparation']['outcomes']) for i in (1,2,3)))
        data=manifest(selection,Path('/RUN'))
        self.assertEqual(len(data['jobs']),56)
        self.assertEqual((data['workers'],data['timeout_seconds'],data['memory_kb']),(4,60,6000000))
        self.assertEqual(len(manifest(selection,Path('/RUN'),True)['jobs']),6)


if __name__=='__main__':unittest.main()
