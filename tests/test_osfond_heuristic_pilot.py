"""Frozen sweep and cross-heuristic scientific validation."""
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import unittest
from analysis.osfond_heuristic_pilot import summarize
from analysis.osfond_matched import validate_record
from campaigns.osfond_heuristic_pilot.freeze import selection
from experiment_support.osfond_heuristic_pilot import manifest,ROOT
from planner.osfond.heuristics import HEURISTIC_VERSIONS


class HeuristicPilotTests(unittest.TestCase):
    def test_exact_frozen_selection_and_geometric_sweep(self):
        data=json.loads((ROOT/'campaigns/osfond_heuristic_pilot/instances.json').read_text())
        self.assertEqual(data,selection())
        self.assertEqual(len(data['instances']),28)
        self.assertEqual(sum(len(r['budgets']) for r in data['instances']),110)
        for row in data['instances']:
            self.assertEqual(row['seed'],0)
            cost=row['reference']['cost']
            expected=sorted({int(Fraction(v)*cost) for v in ('1/4','1/2','1','2')}) if cost else [0,1,2,4]
            self.assertEqual([b['budget'] for b in row['budgets']],expected)
            self.assertEqual(sum(len(b['levels']) for b in row['budgets']),4)
        m=manifest(data,Path('/RUN'))
        self.assertEqual(len(m['jobs']),330)
        self.assertEqual((m['workers'],m['memory_kb'],m['timeout_seconds'],m['cooperative_whole_job_seconds']),(4,6000000,600,590))
        for i in range(0,330,3):
            triple=m['jobs'][i:i+3]
            self.assertEqual({r['heuristic'] for r in triple},{'hmax','utility-sum','andor'})
            self.assertEqual(len({(r['domain'],r['instance'],r['budget']) for r in triple}),1)
            self.assertTrue(all(r['algorithm']=='joint' for r in triple))
            for row in triple:
                self.assertEqual(row['command'][row['command'].index('--heuristic')+1],row['heuristic'])
        sm=manifest(data,Path('/RUN'),True)
        self.assertEqual(len(sm['jobs']),36)
        self.assertEqual(sm['timeout_seconds'],30)

    def rows(self):
        return [dict(domain='x',instance='p1',budget=1,level='1x',normalization='optimal-classical',
            heuristic=h,search_complete=True,status='complete',points=[['10','20']],vectors=[['1','1','10','20']],stop_policy_replayed=True)
            for h in ('hmax','utility-sum','andor')]

    def test_completed_and_partial_contradictions_and_duplicate_rejected(self):
        for complete in (True,False):
            rows=self.rows();rows[-1].update(search_complete=complete,points=[['11','21']])
            with self.assertRaises(ValueError):summarize(rows)
        rows=self.rows();rows[-1]['vectors']=[['0','1','10','20']]
        with self.assertRaises(ValueError):summarize(rows)
        with self.assertRaises(ValueError):summarize(self.rows()[:2])
        with self.assertRaises(ValueError):summarize(self.rows()+[self.rows()[0]])

    def test_incomplete_agreement_is_not_coverage(self):
        rows=self.rows();rows[-1].update(search_complete=False,status='memory-limit')
        summary,queries=summarize(rows)
        self.assertEqual(summary['all_complete'],0)
        self.assertFalse(queries[0]['complete']['andor'])
        self.assertEqual(summary['by_heuristic']['andor']['incomplete_with_search_policies'],1)

    def test_heuristic_provenance_is_not_interchangeable(self):
        for h,version in HEURISTIC_VERSIONS.items():
            if h=='blind':continue
            result=dict(answers=[dict(replayed=True,c_max='1')],complete=False,
                algorithm='joint-frontier-v1',budget='1',heuristic=version)
            validate_record(result,'joint',1,version)
            bad=deepcopy(result);bad['heuristic']='blind-v1'
            with self.assertRaises(ValueError):validate_record(bad,'joint',1,version)

if __name__=='__main__':unittest.main()
