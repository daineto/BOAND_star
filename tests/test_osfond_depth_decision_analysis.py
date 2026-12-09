import unittest
from analysis.osfond_depth_decision import area
class AreaTests(unittest.TestCase):
    def test_exact_area_and_stopping_reference(self):
        self.assertEqual(area([],0,10),0)
        self.assertEqual(area([['10','10']],0,10),1)
        self.assertEqual(area([['5','10']],0,10),0.5)
        self.assertEqual(area([['5','10'],['8','8']],0,10),0.74)
        self.assertEqual(area([['4','4']],4,10),0)
        self.assertEqual(area([],4,4),1)

    def test_risk_reward_points_below_stopping_utility_are_counted(self):
        self.assertAlmostEqual(area([['1','10']],4,10),1/14)
        self.assertAlmostEqual(area([['6','10'],['1','10']],4,10),11/21)
        self.assertEqual(area([['10','10']],4,10),1)
