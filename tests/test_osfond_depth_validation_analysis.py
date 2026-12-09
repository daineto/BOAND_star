"""Reject unmatched conditions and contradictory independently completed fronts."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from analysis.osfond_depth_validation import compare

class ComparisonTests(unittest.TestCase):
    def test_matched_join_and_rejections(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);screen=root/'screen';check=root/'check';confirmation=root/'confirmation'
            oldcfg=('fixed2','fixed4','fixed6','call-quota32-max6')
            common=dict(input_sha256={},workers=4,memory_kb=6000000,timeout_seconds=45,
                cooperative_whole_job_seconds=40,native={},translator={},packages={},python='test',
                grounder='downward-direct',budget_semantics='cmax',utility_seed=0,source_sha256={'planner/test':'same'})
            row=dict(domain='x',original_instance='p1',instance='p1-repeat0',budget=1,
                level='1x',normalization='test',initial_utility='0',maximum_utility='1',
                search_complete=True,status='complete',points=[['1','1']],vectors=[['1','1','1','1']],
                stop_policy_replayed=True,statistics_scope='final-search-result',
                timings={'search_including_heuristic_seconds':1,'bound_evaluation_seconds':0.1},
                execution={'peak_child_rss_kb':100},counters={'expansions':1,'generations':1,'max_open':1})
            for path,manifest,rows in (
                (screen,dict(common,campaign='osfond_depth_decision',version='1',profile='screen'),[dict(row,heuristic=h) for h in oldcfg]),
                (check,dict(common,campaign='osfond_depth_validation',version='1',profile='broad-check'),[dict(row,heuristic='call-quota256-max6')]),
                (confirmation,dict(common,campaign='osfond_depth_decision',version='2',profile='confirmation',jobs=[row]),[])):
                path.mkdir();(path/'status.json').write_text(json.dumps({'state':'finished'}))
                (path/'manifest.json').write_text(json.dumps(manifest));(path/'report.json').write_text(json.dumps({'records':rows}))
            self.assertEqual(compare(screen,check,confirmation)['summary']['queries'],1)
            original=json.loads((check/'manifest.json').read_text());bad=dict(original,workers=3)
            (check/'manifest.json').write_text(json.dumps(bad))
            with self.assertRaises(ValueError):compare(screen,check,confirmation)
            bad=deepcopy(original);bad['source_sha256']['planner/test']='changed'
            (check/'manifest.json').write_text(json.dumps(bad))
            with self.assertRaises(ValueError):compare(screen,check,confirmation)
            (check/'manifest.json').write_text(json.dumps(original))
            record=json.loads((check/'report.json').read_text());record['records'][0]['points']=[['0','0']]
            (check/'report.json').write_text(json.dumps(record))
            with self.assertRaises(ValueError):compare(screen,check,confirmation)
