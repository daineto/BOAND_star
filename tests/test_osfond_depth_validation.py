from pathlib import Path
import unittest
from experiment_support.osfond_depth_validation import manifest,selection
class ValidationTests(unittest.TestCase):
    def test_same_sample_and_new_rule_only(self):
        m=manifest(selection(),Path('/RUN'))
        self.assertEqual(len(m['jobs']),32)
        self.assertEqual({j['heuristic'] for j in m['jobs']},{'call-quota256-max6'})
        self.assertEqual(m['timeout_seconds'],45)
        self.assertEqual(m['cooperative_whole_job_seconds'],40)
        self.assertEqual(len(manifest(selection(),Path('/RUN'),True)['jobs']),2)
