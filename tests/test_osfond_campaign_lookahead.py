"""Portable adaptive/fixed scheduling contracts for both search strategies."""
from pathlib import Path
import unittest
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch
from experiment_support.osfond_campaign_lookahead import configuration, metadata
from experiment_support.osfond_main import manifest
from campaigns.osfond_main.freeze import selection
from experiment_support.osfond_repeated_main import manifest as repeated_manifest, selection as repeated_selection


class CampaignLookaheadTests(unittest.TestCase):
    def test_same_adaptive_rule_for_joint_and_repeated(self):
        data=selection()
        for build in (manifest,repeated_manifest):
            m=build(repeated_selection() if build is repeated_manifest else data,Path('/RUN'),True)
            self.assertEqual(m['version'],'2')
            self.assertEqual(m['andor_lookahead'],configuration())
            for j in m['jobs']:
                if j.get('heuristic','andor')!='andor':continue
                self.assertEqual(j['guidance'],metadata('andor',configuration()))
                cmd=j['command']
                self.assertEqual(cmd[cmd.index('--andor-lookahead')+1],'adaptive')
                self.assertEqual(cmd[cmd.index('--lookahead-depth')+1],'6')

    def test_fixed_controls_preserve_queries(self):
        data=selection()
        for build in (manifest,repeated_manifest):
            adaptive=build(repeated_selection() if build is repeated_manifest else data,Path('/RUN'),True)
            for depth in (2,6):
                fixed=build(repeated_selection() if build is repeated_manifest else data,Path('/RUN'),True,andor_lookahead='fixed',lookahead_depth=depth)
                self.assertEqual(fixed['instances'],adaptive['instances'])
                self.assertEqual(len(fixed['jobs']),len(adaptive['jobs']))
                for j in fixed['jobs']:
                    if j.get('heuristic','andor')!='andor':continue
                    self.assertEqual(j['guidance'],metadata('andor',configuration('fixed',depth)))
                    self.assertEqual(j['command'][j['command'].index('--andor-lookahead')+1],'fixed')
            for options in ({'lookahead_depth':4},{'andor_lookahead':'fixed','lookahead_depth':-1}):
                with self.assertRaises(ValueError):build(repeated_selection() if build is repeated_manifest else data,Path('/RUN'),True,**options)

    def test_collector_rejects_wrong_completed_worker_configuration(self):
        from experiment_support.osfond_campaign_lookahead import collect
        with TemporaryDirectory() as temp:
            item=dict(folder=temp,guidance=metadata('andor',configuration()))
            record=dict(checkpoint_final=True,lookahead_depth=6,
                        lookahead_configuration=configuration(),
                        heuristic_cache=dict(configuration='call-quota256-max6',quota=256,max_depth=6))
            path=Path(temp)/'result.json'
            with patch('experiment_support.osfond_campaign_lookahead.matched.collect',return_value={}):
                path.write_text(json.dumps(record))
                self.assertEqual(collect(item)['lookahead_configuration'],configuration())
                for change in (dict(lookahead_depth=2),dict(lookahead_configuration=configuration('fixed',6)),
                               dict(heuristic_cache=dict(configuration='call-quota256-max6',quota=32,max_depth=6))):
                    path.write_text(json.dumps(dict(record,**change)))
                    with self.assertRaises(ValueError):collect(item)

    def test_invalid_rule_parameters_fail(self):
        for mode,depth in (('adaptive',4),('adaptive',True),('fixed',-1),('unknown',None)):
            with self.assertRaises(ValueError):configuration(mode,depth)


if __name__=='__main__':unittest.main()
