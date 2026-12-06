"""Full-source selection, certified reference reuse and honest unavailable costs."""
import json
from pathlib import Path
import tempfile
import unittest
from experiment_support.osfond_suite import ROOT,budgets,cached_references,collect,manifest
from campaigns.osfond_full_suite.campaign import SOURCE_DATASET


class FullSuiteTests(unittest.TestCase):
    def data(self):return json.loads((ROOT/SOURCE_DATASET/'selection.json').read_text())

    def test_inventory_preserves_every_original_and_marks_duplicate(self):
        rows=self.data()['instances'];old=json.loads((ROOT/'benchmarks/osfond/reference_pilot_v1/source-audit.json').read_text())['sources']
        self.assertEqual(len(rows),248)
        self.assertEqual(len({r['domain'] for r in rows}),14)
        self.assertEqual(sum(r['structural_duplicate_of'] is not None for r in rows),1)
        expected={(r['domain'],r['instance']):(r['domain_sha256'],r['problem_sha256']) for r in old}
        self.assertEqual({(r['domain'],r['instance']):(r['domain_sha256'],r['problem_sha256']) for r in rows},expected)
        self.assertTrue(all('reference_domain_path' in r and 'preparation' in r for r in rows))

    def test_full_manifest_27_reuses_and_221_fresh_classical_references(self):
        data=self.data();cached=cached_references(data['instances'])
        self.assertEqual(len(cached),27)
        self.assertNotIn(('zenotravel','p8'),cached)
        self.assertTrue(all(r['optimal'] and r['replayed'] for r in cached.values()))
        m=manifest(data,Path('/RUN'))
        self.assertEqual(len(m['jobs']),469)
        self.assertEqual(sum(j['stage']=='construction' for j in m['jobs']),248)
        self.assertEqual(sum(j['stage']=='reference' for j in m['jobs']),221)
        self.assertEqual((m['workers'],m['memory_kb'],m['timeout_seconds'],m['cooperative_reference_seconds']),(4,6000000,600,590))
        self.assertTrue(all(j['command'][j['command'].index('--mode')+1]=='deterministic' for j in m['jobs'] if j['stage']=='reference'))
        smoke=manifest(data,Path('/RUN'),True)
        self.assertEqual((len(smoke['instances']),len(smoke['jobs']),len(smoke['cached_references'])),(3,6,0))

    def test_rounding_zero_and_unavailable_references(self):
        self.assertEqual([x['budget'] for x in budgets(dict(cost=1))],[0,1,2])
        self.assertEqual(budgets(dict(cost=1))[0]['levels'],['1/4x','1/2x'])
        self.assertEqual([x['budget'] for x in budgets(dict(cost=3))],[0,1,3,6])
        for cost in (0,None):
            b=budgets(dict(cost=cost));self.assertEqual([x['budget'] for x in b],[0,1,2,4])
            self.assertTrue(all(x['level'].startswith('absolute-') for x in b))

    def reference(self,raw):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as tmp:
            folder=Path(tmp)
            (folder/'execution.json').write_text(json.dumps(dict(returncode=0,wall_seconds=1)))
            (folder/'reference.json').write_text(json.dumps(raw))
            return collect(dict(stage='reference',domain='test',instance='p1',folder=tmp))['reference']

    def test_satisficing_incumbent_is_never_used_as_an_optimal_anchor(self):
        raw=dict(reference=dict(cost=7,plan=[]),replayed=True,optimal=False,complete=False)
        result=self.reference(raw)
        self.assertIsNone(result['cost']);self.assertEqual(result['incumbent_cost'],7)
        self.assertEqual(result['status'],'unresolved-at-limit')
        raw['optimal']=True
        with self.assertRaises(ValueError):self.reference(raw)
        raw['complete']=True
        self.assertEqual(self.reference(raw)['cost'],7)
        raw['replayed']=False
        with self.assertRaises(ValueError):self.reference(raw)

    def test_proven_unsolvable_is_distinct_from_limit(self):
        raw=dict(reference=None,replayed=False,optimal=False,complete=True)
        self.assertEqual(self.reference(raw)['status'],'classically-unsolvable')
        raw['complete']=False
        self.assertEqual(self.reference(raw)['status'],'unresolved-at-limit')

if __name__=='__main__':unittest.main()
