import json
import unittest
from pathlib import Path

from campaigns.journal_prp_open_rooms.campaign import CAMPAIGN
from campaigns.journal_prp_comparison.campaign import CAMPAIGN as LEGACY
from campaigns.journal_prp_comparison.analysis import relation
from experiment_support.campaigns import digest,read_instances


class PRPOpenRoomTests(unittest.TestCase):
    def test_selected_references_are_frozen_and_profiles_do_not_repeat(self):
        first=read_instances(CAMPAIGN,'smoke');rest=read_instances(CAMPAIGN,'probe')
        self.assertEqual((len(first),len(rest)),(1,5))
        self.assertFalse({e['instance'] for e in first}&{e['instance'] for e in rest})
        refs=json.loads(Path('campaigns/journal_prp_open_rooms/references.json').read_text())['references']
        self.assertEqual({e['instance'] for e in first+rest},{r['instance'] for r in refs})
        for r in refs:
            self.assertEqual(digest(r['definition_source']),r['definition_sha256'])
            self.assertRegex(r['boand_manifest_sha256'],r'^[0-9a-f]{64}$')
            self.assertRegex(r['boand_validation_sha256'],r'^[0-9a-f]{64}$')
            self.assertTrue(all(w<999999 for b,w in r['front']))

    def test_configuration_and_infinite_quality_semantics(self):
        self.assertEqual(CAMPAIGN.configurations,LEGACY.configurations)
        self.assertEqual((CAMPAIGN.timeout_seconds,CAMPAIGN.memory_kb,CAMPAIGN.default_workers),(600,6000000,4))
        front=[(5,16),(6,12)]
        self.assertEqual(relation((5,16),front),'on_front')
        self.assertEqual(relation((5,999999),front),'dominated_by_boand')
        self.assertEqual(relation((6,14),front),'dominated_by_boand')


if __name__=='__main__':unittest.main()
