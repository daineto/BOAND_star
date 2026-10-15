import json
from pathlib import Path
import tempfile
import unittest
from analysis.corner_port_certificate import local_certificate,composition_certificate
from analysis.reachable_policy_oracle import exact_front
from experiment_support.benchmark_generators.frozenlake_corner_ports import grid,predicted_front,generate
from experiment_support.benchmark_generators.frozenlake_stages import grid_actions

class CornerPorts(unittest.TestCase):
    def test_original_pddl_local_bounds_and_witnesses(self):
        for h in (4,5,6,9,12,20,40):
            with self.subTest(height=h):self.assertEqual([list(p) for p in local_certificate(h)['front']],predicted_front(h,1))

    def test_slip_cuts_and_composed_witnesses(self):
        for h,k in ((4,2),(5,2),(6,2),(4,3)):
            with self.subTest(height=h,stages=k):
                self.assertEqual([list(p) for p in composition_certificate(h,k)['front']],predicted_front(h,k))

    def test_small_case_agrees_with_full_policy_enumeration(self):
        r=grid(4)
        result=exact_front(grid_actions(r),tuple(r['start']),tuple(r['goal']))
        self.assertEqual([list(p) for p in result['front']],predicted_front(4,1))

    def test_generation_provenance_and_failure_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);result=generate(root/'unchecked',6,2)
            self.assertIsNone(result['instance']['front'])
            self.assertEqual(result['instance']['expected_front'],[[20,52],[23,50],[26,48]])
            checked=generate(root/'checked',4,1,True)
            self.assertEqual(checked['instance']['front'],[[7,16],[8,14]])
            self.assertEqual(checked['instance']['reference_status'],'independently_verified')
            with self.assertRaises(FileExistsError):generate(root/'checked',4,1)
            with self.assertRaises(RuntimeError):generate(root/'limited',4,2,True,seconds=1e-9)
            self.assertFalse((root/'limited').exists())
            json.loads((root/'checked/generation.json').read_text(),parse_constant=lambda x:self.fail(x))
        for h,k in ((True,1),(3,1),(5,0),(5,1.5)):
            with self.assertRaises(ValueError):grid(h,k)

if __name__=='__main__':unittest.main()
