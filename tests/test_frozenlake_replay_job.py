from pathlib import Path
import tempfile
import unittest
from analysis.frozenlake_replay_job import replay
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,grid


class FrozenLakeReplayTests(unittest.TestCase):
    def test_strong_cyclic_and_invalid_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);problem=p/'problem.pddl';policy=p/'policy.out'
            problem.write_text(render(grid('open',3,1)))
            prefix='If holds: (at tile_0_0)\nExecute: (right tile_0_0 tile_1_0 tile_2_0)\n\n'
            policy.write_text(prefix+'If holds: (at tile_1_0)\nExecute: (right-to-wall tile_1_0 tile_2_0 tile_3_0)\n\n')
            request={'domain_path':str(DOMAIN),'problem_path':str(problem),'policies':[[str(policy),[1,2]]]}
            self.assertEqual(replay(request)['status'],'valid')
            policy.write_text(prefix+'If holds: (at tile_1_0)\nExecute: (left-to-wall tile_1_0 tile_0_0 tile_m1_0)\n\n')
            request['policies'][0][1]=[1,999999]
            self.assertEqual(replay(request)['status'],'valid')
            request['policies'][0][1]=[1,2]
            with self.assertRaises(ValueError):replay(request)
            policy.write_text(prefix)
            with self.assertRaises(KeyError):replay(request)
