"""Matched definitions, durable replay and exact frontier/certificate checks."""
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from analysis.osfond_matched import summarize,validate_record
from experiment_support.osfond_matched import ROOT,collect,manifest
from planner.osfond import RobustQuery,search,repeated_constrained_search
from planner.osfond.matched_worker import main as worker
from tests import test_osfond_repeated as repeated_tests


class CheckpointTests(unittest.TestCase):
    def test_checkpoints_are_replayed_incomplete_prefixes_without_changing_work(self):
        from analysis.osfond_replay import replay_policy
        from planner.osfond.evaluation import project_policy
        for solve in (search,repeated_constrained_search):
            plain = solve(repeated_tests.RepeatedConstrainedTests().three_points(),RobustQuery(1),heuristic='hmax')
            task = repeated_tests.RepeatedConstrainedTests().three_points()
            snapshots = []
            result = solve(task,RobustQuery(1),heuristic='hmax',checkpoint=snapshots.append)
            self.assertEqual(result.counters,plain.counters)
            self.assertEqual([s.evaluation.vector for s in result.answers],
                             [s.evaluation.vector for s in plain.answers])
            self.assertEqual([len(s.answers) for s in snapshots],[1,2,3])
            self.assertTrue(all(not s.complete for s in snapshots))
            for snapshot in snapshots:
                for answer in snapshot.answers:
                    e = answer.evaluation
                    self.assertEqual(replay_policy(task,project_policy(answer.strategy)),
                                     (e.c_min,e.c_max,e.u_min,e.u_max))
                if solve is repeated_constrained_search:
                    self.assertEqual(len(snapshot.rounds),len(snapshot.answers))
                    self.assertTrue(all(r['status']=='optimal' for r in snapshot.rounds))

    def test_worker_preserves_replayed_incumbent_on_memory_limit(self):
        selection = json.loads((ROOT/'campaigns/osfond_matched_pilot/instances.json').read_text())
        source = next(r for r in selection['instances'] if r['domain']=='acrobatics' and r['instance']=='p1')
        for name,solve,target in [('joint',search,'search'),
                                  ('repeated',repeated_constrained_search,'repeated_constrained_search')]:
            def failing(*args,**kwargs):
                solve(*args,**kwargs)
                raise MemoryError('simulated after valid checkpoints')
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp)/'result.json'
                with patch('planner.osfond.matched_worker.'+target,side_effect=failing):
                    self.assertEqual(worker([str(ROOT/source['domain_path']),str(ROOT/source['problem_path']),
                        '--budget','2','--algorithm',name,'--cooperative-seconds','20','--output',str(output)]),0)
                record = json.loads(output.read_text())
                validate_record(record,name,2)
                self.assertFalse(record['complete'])
                self.assertEqual([(a['u_min'],a['u_max']) for a in record['answers']],[('10','20')])
                self.assertEqual(json.loads((Path(tmp)/'worker-status.json').read_text())['state'],'memory-limit')
                self.assertEqual(record['checkpoint_count'],1)
                (Path(tmp)/'execution.json').write_text(json.dumps(dict(returncode=0,wall_seconds=1,peak_child_rss_kb=1)))
                row = collect(dict(folder=tmp,algorithm=name,budget=2,initial_utility='0',maximum_utility='20'))
                self.assertEqual(row['status'],'memory-limit')
                self.assertEqual(row['statistics_scope'],'last-replayed-checkpoint')
                self.assertFalse(row['search_complete'])


class DefinitionTests(unittest.TestCase):
    def test_frozen_28_tasks_and_paired_112_commands(self):
        path = ROOT/'campaigns/osfond_matched_pilot/instances.json'
        selection = json.loads(path.read_text())
        data = manifest(selection,Path('/RUN'))
        self.assertEqual(len(selection['instances']),28)
        self.assertEqual(len({r['domain'] for r in selection['instances']}),14)
        self.assertTrue(all(r['seed']==0 for r in selection['instances']))
        self.assertEqual(len(data['jobs']),112)
        self.assertEqual((data['workers'],data['timeout_seconds'],data['memory_kb']),(4,600,6000000))
        self.assertEqual(data['cooperative_whole_job_seconds'],590)
        for i in range(0,len(data['jobs']),2):
            a,b = data['jobs'][i:i+2]
            self.assertEqual((a['domain'],a['instance'],a['budget']),(b['domain'],b['instance'],b['budget']))
            self.assertEqual({a['algorithm'],b['algorithm']},{'joint','repeated'})
            self.assertEqual(a['command'][3:5],b['command'][3:5])
        for row in selection['instances']:
            cost = row['reference']['cost']
            self.assertEqual([b['budget'] for b in row['budgets']],[cost,4*cost] if cost else [1,16])
        smoke = manifest(selection,Path('/RUN'),True)
        self.assertEqual(len(smoke['jobs']),12)
        self.assertEqual(smoke['timeout_seconds'],30)


class AnalysisTests(unittest.TestCase):
    def row(self,algorithm,complete=True,points=None):
        points = points or [['10','20']]
        return dict(domain='test',instance='p1',budget=2,level='1x',normalization='optimal-classical',
                    algorithm=algorithm,search_complete=complete,points=points,
                    vectors=[['1','2',*p] for p in points],status='complete' if complete else 'memory-limit',
                    stop_policy_replayed=True)

    def test_partial_points_do_not_establish_coverage_but_can_be_checked(self):
        summary,pairs = summarize([self.row('joint'),self.row('repeated',False,[['0','10']])])
        self.assertEqual(summary['joint_only_complete'],1)
        self.assertIsNone(pairs[0]['equal_fronts'])
        self.assertEqual(summary['by_algorithm']['repeated']['incomplete_with_search_policies'],1)

    def test_completed_disagreement_and_contradictory_incumbent_fail(self):
        for other in (self.row('repeated',True,[['0','10']]),self.row('repeated',False,[['11','21']])):
            with self.assertRaises(ValueError):
                summarize([self.row('joint'),other])
        other = self.row('repeated');other['vectors'][0][0]='0'
        with self.assertRaises(ValueError):
            summarize([self.row('joint'),other])

    def test_missing_repeated_final_certificate_fails(self):
        record = dict(algorithm='repeated-constrained-v1',budget='2',heuristic='katz-keyder-hmax-v1',
                      complete=True,answers=[dict(c_min='1',c_max='2',u_min='10',u_max='20',
                                                 loss_min='0',loss_max='10',replayed=True)],
                      rounds=[dict(status='optimal',complete=True,loss_min_lt=None,vector=['1','2','10','0'])])
        with self.assertRaises(ValueError):
            validate_record(record,'repeated',2)
        record['complete']=False
        validate_record(record,'repeated',2)


if __name__ == '__main__':
    unittest.main()
