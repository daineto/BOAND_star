from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from campaigns.journal_frozenlake_calibration import run


class CalibrationTests(unittest.TestCase):
    def test_selection_and_fronts(self):
        cases = {c for ladder in run.LADDERS.values() for c in ladder}
        self.assertEqual(len(cases), 14)
        for case in cases:
            pairs = run.expected(case)
            self.assertEqual(len(pairs), case[2]+1)
            self.assertTrue(all(a[0] < b[0] and a[1] > b[1] for a,b in zip(pairs,pairs[1:])))

    def test_followup_fronts(self):
        cases = {c for ladder in run.FOLLOWUP_LADDERS.values() for c in ladder}
        self.assertEqual(len(cases), 12)
        self.assertEqual(run.expected(('open-rooms', 4, 1)), [[6,19],[7,14]])
        self.assertEqual(run.expected(('staircase', 6, 3)), [[44,88],[46,80],[48,72],[50,64]])
        for case in cases:
            self.assertEqual(len(run.expected(case)), case[2]+1)

    def test_stopping_and_anchor_reuse(self):
        manifest = {'ladders': {'height':['a','b','c','d'], 'stages':['a','e','f','g']},
                    'inputs': {s:s for s in 'abcdefg'}}
        calls = []
        def job(directory, configuration, entry):
            calls.append(entry)
            return {'resource_failure':entry in 'bcef'}
        with tempfile.TemporaryDirectory() as tmp, patch.object(run,'job',job):
            rows = run.worker(Path(tmp),'hmax',manifest)
        self.assertEqual(calls, list('abcef'))
        self.assertEqual(len(rows),5)
