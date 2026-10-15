import random
import unittest
from analysis.finite_policy_oracle import front
from analysis.reachable_policy_oracle import exact_front

class FinitePolicyOracle(unittest.TestCase):
    def test_random_graphs_match_full_stationary_enumeration(self):
        rng=random.Random(619)
        for _ in range(160):
            actions={s:[tuple(rng.sample(range(6),rng.randint(1,2))) for _ in range(rng.randint(0,3))] for s in range(5)}
            with self.subTest(actions=actions):self.assertEqual(front(actions,0,5)['front'],exact_front(actions,0,5)['front'])

    def test_cyclic_shortcut(self):
        self.assertEqual(front({0:[(0,2),(1,)],1:[(2,)]},0,2)['front'],[(1,float('inf')),(2,2)])

    def test_initial_goal(self):self.assertEqual(front({},0,0)['front'],[(0,0)])

    def test_limits_raise(self):
        with self.assertRaises(RuntimeError):front({0:[(1,)],1:[(2,)]},0,2,max_nodes=1)

if __name__=='__main__':unittest.main()
