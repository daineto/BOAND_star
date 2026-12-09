"""Depth-study input contracts, original-policy oracles and result consistency."""
from copy import deepcopy
from pathlib import Path
import unittest
from analysis.osfond_depth_study import oracle_study, summarize
from experiment_support.osfond_depth_study import manifest


class DepthStudyTests(unittest.TestCase):
    def test_fixed_queries_depths_repetitions_and_limits(self):
        data=manifest(Path('/RUN'))
        self.assertEqual(len(data['jobs']),120)
        self.assertEqual((data['workers'],data['memory_kb'],data['timeout_seconds'],data['search_seconds']), (4,6000000,15,10))
        self.assertEqual({j['depth'] for j in data['jobs']},set(range(5)))
        self.assertEqual(len({(j['domain'],j['instance'],j['budget']) for j in data['jobs']}),8)
        self.assertEqual(len({j['folder'] for j in data['jobs']}),120)
        for j in data['jobs']:
            self.assertEqual(j['command'][j['command'].index('--lookahead-depth')+1],str(j['depth']))
        self.assertEqual(len(manifest(Path('/RUN'),True)['jobs']),6)

    def test_original_policy_oracle_is_exact_and_reproducible(self):
        a=oracle_study(3,2910)
        self.assertEqual(a,oracle_study(3,2910))
        self.assertEqual(a['stationary_maps'],243)
        self.assertEqual(a['budget_cases'],15)
        self.assertEqual(len(a['rows']),75)
        self.assertEqual(a['totals'][0]['worst_stronger'],0)
        self.assertEqual(a['totals'][0]['best_stronger'],0)

    def test_missing_and_contradictory_results_fail(self):
        rows=[dict(domain='x',instance='p1',budget=1,depth=d,repetition=0,complete=True,
                   status='complete',points=[['1','2']],vectors=[['1','1','1','2']],
                   search_seconds=1,expansions=2,bound_seconds=0.1,wall_seconds=1,peak_rss_kb=100)
              for d in (0,1)]
        self.assertEqual(summarize(rows,(0,1),1)['jobs'],2)
        with self.assertRaises(ValueError):summarize(rows[:1],(0,1),1)
        bad=deepcopy(rows);bad[1]['points']=[['1','3']]
        with self.assertRaises(ValueError):summarize(bad,(0,1),1)
        bad[1].update(complete=False,status='search-limit')
        with self.assertRaises(ValueError):summarize(bad,(0,1),1)
        bad[1]['points']=[['1','1']]
        self.assertEqual(summarize(bad,(0,1),1)['by_depth'][1]['complete'],0)


if __name__=='__main__':unittest.main()
