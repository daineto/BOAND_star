import unittest
from analysis.width5_room_certificate import certificate
from experiment_support.benchmark_generators.frozenlake import label
from experiment_support.benchmark_generators.frozenlake_rooms import grid

class Width5Certificate(unittest.TestCase):
    def test_lower_bounds_and_lifted_original_pddl_witnesses(self):
        result=certificate();start=label(grid(5,5,1)['start'])
        self.assertEqual(result['front'],[(6,20),(7,15)])
        self.assertEqual(result['shortest_paths'],2)
        self.assertEqual([c['potential'][start] for c in result['cases']],[15,20,22])
        self.assertEqual(result['checked_projection_heights'],[5,6,7,8,10,20,40])

if __name__=='__main__':unittest.main()
