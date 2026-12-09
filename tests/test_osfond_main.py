"""Main selection, portable limit propagation and nested ablation contracts."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analysis.osfond_main_ablation import combine
from analysis.osfond_main import summarize
from campaigns.osfond_main.freeze import selection
from experiment_support.osfond_main import manifest, ROOT


class MainCampaignTests(unittest.TestCase):
    def test_frozen_queries_and_numeric_selection(self):
        frozen = json.loads((ROOT/'campaigns/osfond_main/instances.json').read_text())
        self.assertEqual(frozen, selection())
        self.assertEqual(len(frozen['instances']), 159)
        for domain in ('icylake', 'tireworld-truck'):
            self.assertEqual(sorted(int(r['instance'][1:]) for r in frozen['instances']
                                    if r['domain'] == domain), list(range(1,16)))
        main = manifest(frozen, Path('/destination/RUN'))
        self.assertEqual(len(main['jobs']), 1863)
        self.assertEqual(set(main['heuristics']), {'blind','hmax','andor'})
        self.assertEqual(len({j['folder'] for j in main['jobs']}), 1863)
        self.assertEqual(sum(len(r['budgets']) for r in main['instances']), 621)
        self.assertTrue(all(j['algorithm'] == 'joint' for j in main['jobs']))
        self.assertTrue(all(j['command'][j['command'].index('--heuristic')+1] == j['heuristic']
                            for j in main['jobs']))
        small = manifest(frozen, Path('/destination/RUN'), ablation=True)
        self.assertEqual((len(small['instances']), len(small['jobs'])), (26,102))
        self.assertEqual(set(small['heuristics']), {'utility-sum'})
        self.assertEqual(len({r['domain'] for r in small['instances']}), 13)
        self.assertEqual(len(manifest(frozen, Path('/RUN'), True)['jobs']),36)

    def test_limits_propagate_and_invalid_values_fail(self):
        data = selection()
        m = manifest(data, Path('/RUN'), workers=2, memory_kb=2000000,
                     time_limit=90, cooperative_seconds=80)
        self.assertEqual((m['workers'],m['memory_kb'],m['timeout_seconds'],
                          m['cooperative_whole_job_seconds']), (2,2000000,90,80))
        self.assertTrue(all(j['command'][j['command'].index('--cooperative-seconds')+1]=='80'
                            for j in m['jobs']))
        for options in ({'workers':0},{'memory_kb':0},{'time_limit':0},
                        {'time_limit':10,'cooperative_seconds':10}):
            with self.assertRaises(ValueError):manifest(data,Path('/RUN'),**options)
        bad = deepcopy(data); bad['instances'].pop()
        with self.assertRaises(ValueError):manifest(bad,Path('/RUN'))

    def test_preflight_has_fixed_domain_sample_and_two_budgets(self):
        data = selection(); original = deepcopy(data)
        m = manifest(data, Path('/RUN'), preflight=True)
        self.assertEqual((len(m['instances']),len(m['jobs'])), (26,208))
        self.assertEqual(m['profile'],'preflight')
        self.assertEqual(m['preflight_version'],'2')
        self.assertEqual((m['timeout_seconds'],m['cooperative_whole_job_seconds']), (10,8))
        self.assertEqual(set(m['heuristics']), {'blind','hmax','utility-sum','andor'})
        self.assertEqual({f"{r['domain']}/{r['instance']}" for r in m['instances']}, set(data['ablation_instances']))
        self.assertEqual(len({r['domain'] for r in m['instances']}),13)
        for r in m['instances']:
            self.assertEqual({b['budget'] for b in r['budgets']}, {r['reference']['cost'],2*r['reference']['cost']})
        for i in range(0,len(m['jobs']),4):
            group=m['jobs'][i:i+4]
            self.assertEqual(len({(r['domain'],r['instance'],r['budget']) for r in group}),1)
            self.assertEqual({r['heuristic'] for r in group},set(m['heuristics']))
        self.assertEqual(len(manifest(data,Path('/RUN'),True,preflight=True)['jobs']),24)
        custom=manifest(data,Path('/RUN'),preflight=True,time_limit=20,cooperative_seconds=18,workers=2)
        self.assertEqual((custom['timeout_seconds'],custom['cooperative_whole_job_seconds'],custom['workers']), (20,18,2))
        self.assertEqual(data,original)
        with self.assertRaises(ValueError):manifest(data,Path('/RUN'),preflight=True,ablation=True)

    def test_preflight_resource_limits_do_not_imply_complete_fronts(self):
        rows = [dict(domain='x', instance='p1', budget=1, level='1x', normalization='optimal-classical',
                     heuristic=h, search_complete=False, status='cooperative-limit', points=[],
                     vectors=[], stop_policy_replayed=True)
                for h in ('blind','hmax','utility-sum','andor')]
        summary,_=summarize(rows,heuristics=('blind','hmax','utility-sum','andor'))
        self.assertEqual(summary['all_complete'],0)
        self.assertEqual(summary['by_heuristic']['blind']['stopping_checkpoints'],1)

    def test_preflight_export_flags_unchecked_preprocessing(self):
        from analysis.osfond_main import export
        from contextlib import redirect_stdout
        from io import StringIO
        with TemporaryDirectory() as temp:
            root=Path(temp); run=root/'run'; run.mkdir()
            rows=[dict(domain='x',instance='p1',budget=1,level='1x',normalization='optimal-classical',
                       heuristic=h,search_complete=False,status='time-limit',points=[],vectors=[],
                       stop_policy_replayed=h!='andor',statistics_scope='last-replayed-checkpoint',
                       execution=dict(wall_seconds=10,peak_child_rss_kb=100))
                  for h in ('blind','hmax','utility-sum','andor')]
            (run/'manifest.json').write_text(json.dumps(dict(profile='preflight',preflight_version='1')))
            (run/'report.json').write_text(json.dumps(dict(campaign='osfond_main',version='1',records=rows)))
            (run/'status.json').write_text(json.dumps(dict(state='finished')))
            with redirect_stdout(StringIO()):export(run,root/'out')
            checked=json.loads((root/'out/validation.json').read_text())
            self.assertEqual(checked['initial_replays'],3)
            self.assertFalse(checked['all_inputs_replayed'])
            self.assertEqual(checked['jobs_without_initial_replay'][0]['heuristic'],'andor')
            summary=json.loads((root/'out/summary.json').read_text())['summary']
            self.assertEqual(summary['all_complete'],0)

    def test_blind_is_a_required_matched_control(self):
        rows = [dict(domain='x', instance='p1', budget=1, level='1x', normalization='optimal-classical',
                     heuristic=h, search_complete=True, status='complete', points=[['10','20']],
                     vectors=[['1','1','10','20']], stop_policy_replayed=True)
                for h in ('blind','hmax','andor')]
        self.assertEqual(summarize(rows)[0]['all_complete'],1)
        with self.assertRaises(ValueError):summarize(rows[1:])
        rows[0]['points'] = [['10','21']]
        with self.assertRaises(ValueError):summarize(rows)

    def test_ablation_reuses_only_matched_controls(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for name, profile, heuristics in (
                    ('main', 'paper', ('blind','hmax','andor')),
                    ('small', 'ablation', ('utility-sum',))):
                folder = root/name; folder.mkdir()
                rows = [dict(domain='x', instance='p1', budget=1, heuristic=h) for h in heuristics]
                common = dict(workers=4, memory_kb=6000000, timeout_seconds=600,
                              cooperative_whole_job_seconds=590, selection_version='v2',
                              evaluation_selection_sha256='same', budget_semantics='cmax',
                              utility_seed=0, pythonhashseed='0', native={}, translator={}, packages={}, machine={})
                m = dict(common, campaign='osfond_main', version='1', profile=profile, jobs=rows,
                         source_sha256={'planner/osfond/search.py':'same'}, input_sha256={'task':'same'})
                (folder/'manifest.json').write_text(json.dumps(m))
                (folder/'report.json').write_text(json.dumps(dict(campaign='osfond_main',version='1',records=rows)))
                (folder/'status.json').write_text(json.dumps(dict(state='finished')))
            with patch('analysis.osfond_main_ablation.export') as export:
                combine(root/'main', root/'small', root/'out')
                report = json.loads((root/'out/evidence/report.json').read_text())
                self.assertEqual({r['heuristic'] for r in report['records']}, {'hmax','utility-sum','andor'})
                self.assertEqual(export.call_count,1)
            path = root/'small/manifest.json'
            m = json.loads(path.read_text()); m['memory_kb'] = 3000000
            path.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError, 'Unmatched ablation conditions'):
                combine(root/'main', root/'small', root/'invalid')

            from experiment_support.osfond_campaign_lookahead import configuration
            for name in ('main','small'):
                folder=root/name;m=json.loads((folder/'manifest.json').read_text())
                m.update(version='2',memory_kb=6000000,andor_lookahead=configuration())
                (folder/'manifest.json').write_text(json.dumps(m))
                r=json.loads((folder/'report.json').read_text());r['version']='2'
                (folder/'report.json').write_text(json.dumps(r))
            with patch('analysis.osfond_main_ablation.export'):
                combine(root/'main',root/'small',root/'v2')
            m=json.loads(path.read_text());m['andor_lookahead']=configuration('fixed',2)
            path.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'settings or definitions differ'):
                combine(root/'main',root/'small',root/'invalid-v2')

    def test_final_validation_failure_does_not_leave_running_status(self):
        from experiment_support.osfond_main import run
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            status = folder/'status.json'

            def failed(data, path, smoke, **hooks):
                hooks['build_manifest'](data, folder, smoke)
                status.write_text(json.dumps(dict(state='running')))
                raise ValueError('Final validation failed')

            with patch('experiment_support.osfond_main.matched.run', side_effect=failed):
                with self.assertRaisesRegex(ValueError, 'Final validation failed'):
                    run(selection(), folder/'instances.json')
            self.assertEqual(json.loads(status.read_text())['state'], 'validation-failed')


if __name__ == '__main__':
    unittest.main()
