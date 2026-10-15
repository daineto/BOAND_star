import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from experiment_support.benchmark_generators import frozenlake_family as family
from experiment_support.benchmark_generators import frozenlake, frozenlake_recovery
from experiment_support.benchmark_generators import frozenlake_rooms, frozenlake_stages, frozenlake_corner_ports


class FamilyGeneratorTests(unittest.TestCase):
    def test_existing_geometry_is_preserved(self):
        cases = [
            ('corner', {'height': 4}, frozenlake.grid('corner', 3, 4)),
            ('recovery', {'height': 5}, frozenlake_recovery.grid(5)),
            ('staircase', {'stages': 2}, frozenlake_stages.grid(2)),
            ('open-rooms', {'width': 5, 'height': 6, 'stages': 2}, frozenlake_rooms.grid(5, 6, 2)),
            ('corner-bypass', {'height': 4, 'stages': 2}, frozenlake_corner_ports.grid(4, 2)),
        ]
        for name, parameters, old in cases:
            with self.subTest(name=name):
                new, _ = family.build(name, **parameters)
                self.assertEqual(frozenlake.render(new), frozenlake.render(old))

    def test_verified_fronts_and_common_metadata(self):
        cases = [('corner', {'height': 4}, [[1, 9], [5, 7]]),
                 ('recovery', {'height': 5, 'tail': 'pit'}, [[2, 'infinity'], [3, 9], [5, 7]]),
                 ('corner-bypass', {'height': 4}, [[7, 16], [8, 14]]),
                 ('top-entry', {'height': 4}, [[6, 13]]),
                 ('barrier', {'width': 5, 'height': 5}, [])]
        with tempfile.TemporaryDirectory() as tmp:
            for i, (name, parameters, expected) in enumerate(cases):
                with self.subTest(name=name):
                    output = Path(tmp)/str(i)
                    data = family.generate(output, name, verify=True, **parameters)
                    self.assertEqual(data['instances'][0]['front'], expected)
                    self.assertEqual(data['reference']['status'], 'independently_verified')
                    self.assertEqual(json.loads((output/'generation.json').read_text()), data)
                    problem = output/(data['instances'][0]['instance']+'.pddl')
                    self.assertEqual(hashlib.sha256(problem.read_bytes()).hexdigest(), data['instances'][0]['pddl_sha256'])

    def test_top_entry_matches_historical_probe(self):
        from analysis.frozenlake_top_entry_probe import room
        for height in (3, 4, 8):
            self.assertEqual(frozenlake.render(family.top_entry(height)), frozenlake.render(room(height)))

    def test_unknown_costs_and_failed_checks_do_not_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/'candidate'
            data = family.generate(output, 'recovery', height=5)
            self.assertIsNone(data['instances'][0]['front'])
            with self.assertRaises(FileExistsError):
                family.generate(output, 'corner', height=4)
            failed = Path(tmp)/'failed'
            with self.assertRaises(RuntimeError):
                family.generate(failed, 'corner-bypass', height=4, verify=True, max_nodes=1)
            self.assertFalse(failed.exists())

    def test_invalid_or_unused_parameters(self):
        for name, parameters in [('corner', {'height': 4, 'stages': 2}),
                                 ('open-rooms', {'height': 4}),
                                 ('staircase', {'stages': 1, 'size': 7}),
                                 ('corner', {'height': True}),
                                 ('mixed-rooms', {'rooms': 'C'})]:
            with self.subTest(name=name, parameters=parameters), self.assertRaises(ValueError):
                family.build(name, **parameters)
