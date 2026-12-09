"""Frozen selection, matched resources and repeated longer-depth comparisons."""
from pathlib import Path
import unittest
from experiment_support.osfond_depth_decision import manifest,selection

class DecisionTests(unittest.TestCase):
    def test_screen(self):
        data=manifest(selection(),Path('/RUN'))
        self.assertEqual(len(data['jobs']),128)
        self.assertEqual(len({j['domain'] for j in data['jobs']}),13)
        self.assertEqual(len({j['folder'] for j in data['jobs']}),128)
        self.assertEqual(data['memory_kb'],6000000)
        self.assertEqual(data['cooperative_whole_job_seconds'],40)
        for job in data['jobs']:
            self.assertEqual(job['command'][job['command'].index('--configuration')+1],job['heuristic'])
    def test_confirm(self):
        data=manifest(selection(),Path('/RUN'),cases=[('elevators','p1','1x')],seconds=180,repetitions=2)
        self.assertEqual(len(data['jobs']),10)
        self.assertEqual(data['profile'],'confirmation')
        self.assertEqual(data['cooperative_whole_job_seconds'],175)
        self.assertEqual(len({j['folder'] for j in data['jobs']}),10)
