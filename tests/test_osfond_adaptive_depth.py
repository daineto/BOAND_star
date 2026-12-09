"""Experimental choices remain completed admissible depth estimates."""
from fractions import Fraction
from itertools import product
import random
import unittest
from analysis.osfond_adaptive_depth import AdaptiveBounds, CONFIGURATIONS
from analysis.osfond_heuristic_candidates import random_task
from analysis.osfond_replay import replay_policy
from planner.osfond.heuristics import AndOrUtilityBounds,LookaheadTimeout


class AdaptiveDepthTests(unittest.TestCase):
    def test_exact_original_policy_bounds_for_every_rule(self):
        rng=random.Random(2911)
        for i in range(10):
            task=random_task(rng,i);states=[frozenset({f's{s}'}) for s in range(4)]
            choices=[[None]+[a.name for a in task.actions(s) if a.kind=='original'] for s in states]
            policies=[]
            for names in product(*choices):
                try:policies.append(replay_policy(task,{s:n for s,n in zip(states,names) if n is not None}))
                except ValueError:pass
            for budget in (0,Fraction(1,2),1,2,4):
                feasible=[p for p in policies if p[1]<=budget]
                exact=min(task.maximum_utility-p[2] for p in feasible),min(task.maximum_utility-p[3] for p in feasible)
                base=AndOrUtilityBounds(task,0).estimate(task.initial_state,budget)
                high=AndOrUtilityBounds(task,6).estimate(task.initial_state,budget)
                for rule in CONFIGURATIONS:
                    model=AdaptiveBounds(task,rule,quota=2)
                    bound=model.estimate(task.initial_state,budget)
                    self.assertTrue(all(b<=h<=u<=e for b,h,u,e in zip(base,bound,high,exact)))
                    self.assertEqual(bound,model.estimate(task.initial_state,budget))
                    self.assertGreater(model.estimate.cache_info().hits,0)

    def test_quota_falls_back_but_global_deadline_interrupts(self):
        task=random_task(random.Random(2911),0)
        model=AdaptiveBounds(task,'call-quota',quota=0)
        self.assertEqual(model.estimate(task.initial_state,4),AndOrUtilityBounds(task,0).estimate(task.initial_state,4))
        self.assertGreater(model.quota_stops,0)
        self.assertEqual(model.quota_start,None)
        model=AdaptiveBounds(task,'call-quota',expired=lambda:True)
        with self.assertRaises(LookaheadTimeout):model.estimate(task.initial_state,4)

    def test_depth_can_vary_within_task_and_static_choice_stays_fixed(self):
        task=random_task(random.Random(2911),0)
        dynamic=AdaptiveBounds(task,'call-branch',node_budget=5)
        static=AdaptiveBounds(task,'task-branch',node_budget=5)
        for budget in (0,1,2,4):
            for s in [frozenset({f's{i}'}) for i in range(4)]:
                dynamic.estimate(s,budget);static.estimate(s,budget)
        self.assertGreater(len(dynamic.chosen),1)
        self.assertEqual(len(static.chosen),1)


if __name__=='__main__':unittest.main()
