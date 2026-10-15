import json
import tempfile
import unittest
from pathlib import Path

from analysis.reachable_policy_oracle import exact_front
from analysis.serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake import DOMAIN, label, render
from experiment_support.benchmark_generators.frozenlake_stages import grid_actions
from experiment_support.benchmark_generators.frozenlake_open_rooms import generate, grid, source_room


class OpenRoomTests(unittest.TestCase):
    def test_original_pddl_actions_and_complete_fronts(self):
        base = Path('benchmarks/journal_tradeoffs/open_rooms')
        records = json.loads((base / 'generation.json').read_text())['instances']
        references = {'verified03-control': [(2, 10), (3, 4)], 'open-rooms-k01-p2': [(4, 10)]}
        references.update({f'open-rooms-k{k:02d}-p3': [(11*k-6+j, 27*k-11-4*j) for j in range(k+1)]
                           for k in (1, 2, 3)})
        for record in records:
            choices = original_actions(base / 'domain.pddl', base / (record['instance'] + '.pddl'))
            geometry = grid_actions(record)
            self.assertEqual({s: sorted(tuple(a['outcomes']) for a in values) for s, values in choices.items()},
                             {label(s): sorted(tuple(sorted(label(t) for t in outcomes)) for outcomes in values)
                              for s, values in geometry.items()})
            result = exact_front({s: [tuple(a['outcomes']) for a in values] for s, values in choices.items()},
                                 label(record['start']), label(record['goal']))
            self.assertEqual(result['front'], references[record['instance']])
            self.assertEqual(result['minimum_proper_best'], references[record['instance']][0][0])
            if record['ports'] == 3:
                self.assertEqual(result['strong_policies'], 3 ** record['stages'])

    def test_room_interiors_and_only_two_exterior_contacts_are_preserved(self):
        source = source_room()
        for stages in (1, 2, 3):
            for ports in (2, 3):
                record = grid(stages, ports)
                cells = {(x,y):kind for x,y,kind in record['cells']}
                for x,y in record['room_origins']:
                    interior = {(x+a,y+b) for a,b,kind in source['cells']}
                    for a,b,kind in source['cells']:
                        self.assertEqual(cells[x+a,y+b],kind)
                    contacts = set()
                    for a,b in interior:
                        if cells[a,b] != 'ice':
                            continue
                        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                            target = a+dx,b+dy
                            if target not in interior and cells.get(target) == 'ice':
                                contacts.add(((a,b),target))
                    self.assertEqual(contacts,{((x,y+1),(x-1,y+1)),((x+2,y+2),(x+3,y+2))})

    def test_regeneration_and_domain_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first,second = generate(root/'a'),generate(root/'b')
            self.assertEqual(first,second)
            self.assertEqual((root/'a/domain.pddl').read_bytes(),DOMAIN.read_bytes())
            for record in first['instances']:
                file = record['instance']+'.pddl'
                self.assertEqual((root/'a'/file).read_bytes(),(root/'b'/file).read_bytes())
            with self.assertRaises(FileExistsError):
                generate(root/'a')
        base=Path('benchmarks/journal_tradeoffs/open_rooms')
        for record in json.loads((base/'generation.json').read_text())['instances']:
            if record['ports']:
                self.assertEqual(render(grid(record['stages'],record['ports'])),(base/(record['instance']+'.pddl')).read_text())

    def test_invalid_parameters(self):
        for value in (0,-1,True,1.5):
            with self.assertRaises(ValueError):
                grid(value)
        for value in (0,1,True,2.5):
            with self.assertRaises(ValueError):
                grid(1,value)


if __name__ == '__main__':
    unittest.main()
