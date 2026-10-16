import json
from pathlib import Path
import unittest
import tempfile
from campaigns.journal_tradeoffs.diversity import CAMPAIGN,BASE,SELECTION,SMOKE
from campaigns.journal_tradeoffs.campaign import CAMPAIGN as PILOT
from campaigns.journal_tradeoffs.diversity_run import prepare
from experiment_support.benchmark_generators.frozenlake_family import build
from experiment_support.benchmark_generators.frozenlake import render
from experiment_support.campaigns import digest,approved_manifest_migration

ROOT=Path(__file__).resolve().parents[1]


class DiversitySuiteTests(unittest.TestCase):
    def test_fixed_manifest_and_references(self):
        entries=prepare('diversity')
        self.assertEqual(len(entries),16)
        self.assertEqual(len({e['identity'] for e in entries}),16)
        self.assertEqual(sum(not e['expected_front'] for e in entries),1)
        self.assertEqual(sum(e['resource_limited_tier'] for e in entries),1)
        self.assertEqual(sum(len(e['expected_front']) for e in entries if not e['resource_limited_tier']),44)
        self.assertEqual(max(len(e['expected_front']) for e in entries),11)
        for e in entries:
            self.assertEqual(Path(e['problem_path']).stem,e['identity'])
            self.assertEqual(digest(Path(e['problem_path'])),e['problem_sha256'])

    def test_inputs_reproduce_from_reviewed_parameters(self):
        references=json.loads((BASE/'diversity-references.json').read_text())['instances']
        entries={e['identity']:e for e in prepare('diversity')}
        for identity,family,parameters,costs,reason in SELECTION:
            with self.subTest(instance=identity):
                record,_=build(family,**parameters);record['instance']=identity
                self.assertEqual(render(record),Path(entries[identity]['problem_path']).read_text())
                self.assertEqual(references[identity]['costs'],costs)

    def test_shared_domain_and_verified_relocation(self):
        entries=prepare('diversity')
        self.assertEqual(len({e['domain_path'] for e in entries}),1)
        folder=ROOT/'benchmarks/journal_tradeoffs/diversity_v2'
        self.assertEqual(len(list(folder.rglob('domain.pddl'))),1)
        self.assertEqual(len(list((folder/'instances').glob('*.pddl'))),16)
        self.assertEqual(len(list((folder/'metadata').glob('*.json'))),16)
        ledger=json.loads((BASE/'manifest-migrations.json').read_text())['migrations'][0]
        self.assertIsNotNone(approved_manifest_migration(CAMPAIGN,ledger['from_sha256'],digest(CAMPAIGN.instance_manifest)))
        self.assertEqual(len(ledger['files']),48)
        for entry in ledger['files']:
            self.assertEqual(digest(ROOT/entry['to']),entry['sha256'])

    def test_authoring_uses_shared_layout_and_refuses_overwrite(self):
        from campaigns.journal_tradeoffs.freeze_diversity import freeze
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'collection';manifest=root/'manifest.json';reference=root/'references.json'
            freeze(folder,manifest,reference,selection=SELECTION[:2],root=root)
            data=json.loads(manifest.read_text())
            self.assertEqual(len({e['domain_path'] for e in data['instances']}),1)
            for entry in data['instances']:
                self.assertEqual(digest(root/entry['problem_path']),entry['problem_sha256'])
                self.assertTrue((folder/'metadata'/(entry['instance']+'.json')).exists())
            with self.assertRaises(FileExistsError):
                freeze(folder,manifest,reference,selection=SELECTION[:2],root=root)

    def test_old_pilot_and_smoke_remain_distinct(self):
        self.assertEqual(PILOT.version,'1')
        self.assertEqual(CAMPAIGN.version,'2')
        self.assertNotEqual(PILOT.instance_manifest,CAMPAIGN.instance_manifest)
        entries=prepare('smoke')
        self.assertEqual({e['identity'] for e in entries},set(SMOKE))
        self.assertTrue(any(not e['expected_front'] for e in entries))
        self.assertTrue(any(any(w==999999 for b,w in e['expected_front']) for e in entries))
