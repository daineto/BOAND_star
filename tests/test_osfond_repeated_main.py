"""Baseline selection, resources and exact matched output contracts."""
from copy import deepcopy
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout
from io import StringIO
from experiment_support.osfond_repeated_main import selection,manifest
from analysis.osfond_repeated_main import summarize
from analysis.osfond_repeated_comparison import compare


class RepeatedMainTests(unittest.TestCase):
    def test_exact_main_and_paired_preflight_definitions(self):
        s=selection();m=manifest(s,Path('/RUN'))
        self.assertEqual((len(m['instances']),len(m['jobs'])),(159,621))
        self.assertEqual(m['algorithms'],{'repeated':'repeated-constrained-v1'})
        self.assertEqual((m['timeout_seconds'],m['cooperative_whole_job_seconds'],m['workers'],m['memory_kb']),(600,590,4,6000000))
        self.assertEqual(m['lookahead_depth'],6)
        for j in m['jobs']:
            self.assertEqual(j['command'][j['command'].index('--algorithm')+1],'repeated')
            self.assertEqual(j['command'][j['command'].index('--heuristic')+1],'andor')
        p=manifest(s,Path('/RUN'),preflight=True)
        self.assertEqual((len(p['instances']),len(p['jobs'])),(26,104))
        self.assertEqual((p['timeout_seconds'],p['cooperative_whole_job_seconds']),(10,8))
        self.assertEqual(len({(r['domain'],r['instance'],r['budget']) for r in p['jobs']}),52)
        self.assertEqual(set(p['algorithms']),{'joint','repeated'})
        self.assertEqual(len(manifest(s,Path('/RUN'),True)['jobs']),12)
        self.assertEqual(len(manifest(s,Path('/RUN'),True,preflight=True)['jobs']),12)
        custom=manifest(s,Path('/RUN'),workers=2,time_limit=90,cooperative_seconds=80,memory_kb=3000000)
        self.assertEqual((custom['workers'],custom['timeout_seconds'],custom['cooperative_whole_job_seconds'],custom['memory_kb']),(2,90,80,3000000))
        with self.assertRaises(ValueError):manifest(s,Path('/RUN'),workers=0)

    def test_matched_fronts_and_representatives_must_agree(self):
        rows=[dict(domain='x',instance='p1',budget=1,algorithm=a,level='1x',normalization='optimal-classical',
                   points=[['1','2']],vectors=[['1','1','1','2']],search_complete=True,status='complete',stop_policy_replayed=True)
              for a in ('joint','repeated')]
        self.assertEqual(summarize(rows)[0]['both_complete'],1)
        self.assertEqual(summarize(rows[1:])[0]['by_algorithm']['repeated']['complete'],1)
        bad=deepcopy(rows);bad[1]['points']=[['1','3']]
        with self.assertRaises(ValueError):summarize(bad)
        with self.assertRaises(ValueError):summarize(rows[1:]+rows[1:])

    def test_comparison_reuses_main_controls_and_rejects_mismatches(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            for name,campaign,algorithm in (('main','osfond_main','joint'),('baseline','osfond_repeated_main','repeated')):
                folder=root/name;folder.mkdir()
                row=dict(domain='x',instance='p1',budget=1,algorithm=algorithm,heuristic='andor',level='1x',normalization='optimal-classical',
                    points=[['1','2']],vectors=[['1','1','1','2']],search_complete=True,status='complete',stop_policy_replayed=True,
                    statistics_scope='final-search-result',execution=dict(wall_seconds=1,peak_child_rss_kb=100))
                m=dict(campaign=campaign,version='1',profile='paper',jobs=[row],
                    heuristics={'andor':{'version':'andor-utility-loss-v1','lookahead_depth':2}},heuristic='andor-utility-loss-v1',lookahead_depth=2,
                    workers=4,memory_kb=6000000,timeout_seconds=600,cooperative_whole_job_seconds=590,
                    selection_version='v2',evaluation_selection_sha256='same',budget_semantics='cmax',utility_seed=0,pythonhashseed='0',
                    machine={},native={},translator={},packages={},source_sha256={'planner/osfond/search.py':'same'},input_sha256={'task':'same'})
                (folder/'manifest.json').write_text(json.dumps(m));(folder/'report.json').write_text(json.dumps(dict(campaign=campaign,version='1',records=[row])))
                (folder/'status.json').write_text(json.dumps(dict(state='finished')))
            with redirect_stdout(StringIO()):s=compare(root/'main',root/'baseline',root/'out')
            self.assertEqual(s['both_complete'],1)
            p=root/'baseline/manifest.json';old=json.loads(p.read_text())
            for change in ({'workers':2},{'lookahead_depth':4},{'input_sha256':{'task':'different'}},{'source_sha256':{'planner/osfond/search.py':'different'}}):
                p.write_text(json.dumps(dict(old,**change)))
                with self.assertRaises(ValueError):compare(root/'main',root/'baseline',root/'bad')

            # New definitions retain the same strict matching contract, including
            # the full adaptive rule rather than merely its maximum depth.
            from experiment_support.osfond_campaign_lookahead import configuration,metadata
            setting=configuration();guidance=metadata('andor',setting)
            for name in ('main','baseline'):
                folder=root/name
                m=json.loads((folder/'manifest.json').read_text()) if name=='main' else deepcopy(old)
                m.update(version='2',andor_lookahead=setting,heuristic=guidance['version'],
                         lookahead_depth=6,heuristics={'andor':guidance})
                (folder/'manifest.json').write_text(json.dumps(m))
                report=json.loads((folder/'report.json').read_text());report['version']='2'
                (folder/'report.json').write_text(json.dumps(report))
            with redirect_stdout(StringIO()):s=compare(root/'main',root/'baseline',root/'v2')
            self.assertEqual(s['both_complete'],1)
            p=root/'baseline/manifest.json';m=json.loads(p.read_text())
            for setting in (configuration('fixed',6),dict(configuration(),node_quota=32)):
                p.write_text(json.dumps(dict(m,andor_lookahead=setting)))
                with self.assertRaisesRegex(ValueError,'configurations differ'):
                    compare(root/'main',root/'baseline',root/'invalid-v2')

    def test_collection_script_archives_raw_data_and_metadata_without_itself(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);scripts=root/'campaigns/osfond_repeated_main';scripts.mkdir(parents=True)
            source=Path(__file__).resolve().parents[1]/'campaigns/osfond_repeated_main/collect.sh'
            shutil.copy2(source,scripts/'collect.sh')
            (root/'.venv/bin').mkdir(parents=True);(root/'.venv/bin/python').symlink_to(sys.executable)
            run=root/'runs/osfond_repeated_main/fixture';run.mkdir(parents=True)
            (run/'manifest.json').write_text(json.dumps(dict(profile='preflight',jobs=[{}])))
            (run/'report.json').write_text(json.dumps(dict(records=[{}])))
            (run/'status.json').write_text(json.dumps(dict(state='finished')))
            (root/'outputs/osfond-repeated-main').mkdir(parents=True)
            (root/'README').write_text('fixture')
            subprocess.run(['git','init','-q'],cwd=root,check=True)
            subprocess.run(['git','add','README'],cwd=root,check=True)
            subprocess.run(['git','-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Fixture'],cwd=root,check=True)
            subprocess.run([str(scripts/'collect.sh'),'runs/osfond_repeated_main/fixture','outputs/delivery'],cwd=root,check=True,capture_output=True,text=True)
            with tarfile.open(root/'outputs/delivery/results.tar.gz') as archive:
                names=archive.getnames()
                self.assertIn('runs/osfond_repeated_main/fixture/report.json',names)
                self.assertIn('revision.txt',names)
                self.assertIn('submodules.txt',names)
                self.assertFalse(any('results.tar.gz' in n for n in names))
            subprocess.run(['sha256sum','-c','results.tar.gz.sha256'],cwd=root/'outputs/delivery',check=True,capture_output=True)
            bad=subprocess.run([str(scripts/'collect.sh'),'runs/osfond_repeated_main/fixture','outputs/osfond-repeated-main/delivery'],cwd=root,capture_output=True)
            self.assertNotEqual(bad.returncode,0)


if __name__=='__main__':unittest.main()
