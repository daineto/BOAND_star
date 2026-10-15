import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from experiment_support.benchmark_generators.frozenlake import DOMAIN,render
from experiment_support.benchmark_generators.frozenlake_rooms import compose_rooms,generate,grid
from experiment_support.benchmark_generators.frozenlake_open_followup import grid as followup_grid
from experiment_support.benchmark_generators.frozenlake_open_rooms import grid as old_grid
from experiment_support.benchmark_generators.frozenlake_stages import grid_actions


class ParameterizedRoomTests(unittest.TestCase):
    def test_frozen_geometries_are_byte_identical(self):
        base=Path('benchmarks/journal_tradeoffs/open_followup')
        for types in ('A','B','AB','AAAA'):
            record=followup_grid(types)
            self.assertEqual(render(record),(base/(record['instance']+'.pddl')).read_text())
        for k in (1,2,3,4):
            record=grid(3,4,k);old=old_grid(k)
            for field in ('cells','width','height','start','goal','stage_entries','stage_exits','room_origins'):
                self.assertEqual(record[field],old[field])

    def test_dimensions_room_contacts_and_slip_cuts(self):
        for width,height in ((2,3),(3,3),(3,5),(4,4),(5,6)):
            record=grid(width,height,2)
            cells={(x,y):kind for x,y,kind in record['cells']}
            self.assertEqual(len(cells),record['width']*record['height'])
            for x,y in record['room_origins']:
                core={(x+a,y+b) for a in range(width) for b in range(height)}
                contacts=set()
                for a,b in core:
                    self.assertEqual(cells[a,b],'wall' if (a-x,b-y)==(width-1,0) else 'ice')
                    if cells[a,b]!='ice':continue
                    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        target=a+dx,b+dy
                        if target not in core and cells.get(target)=='ice':contacts.add(((a,b),target))
                self.assertEqual(contacts,{((x,y+1),(x-1,y+1)),((x+width-1,y+2),(x+width,y+2))})
            A=grid_actions(record);start,goal=tuple(record['start']),tuple(record['goal'])
            for removed in {tuple(p) for p in record['stage_entries']+record['stage_exits']}-{start,goal}:
                pending=[start];seen={start}
                while pending:
                    for outcomes in A.get(pending.pop(),()):
                        for target in outcomes:
                            if target!=removed and target not in seen:seen.add(target);pending.append(target)
                self.assertNotIn(goal,seen)

    def test_verification_distinguishes_front_types(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for w,h,expected in ((3,4,[[5,16],[6,12]]),(4,4,[[6,13]]),(3,3,[[5,'infinity']])):
                output=root/f'{w}x{h}'
                result=generate(output,width=w,height=h,stages=1,verify=True)
                record=result['instances'][0]
                self.assertEqual(record['front'],expected)
                self.assertEqual(record['reference']['status'],'independently_verified')
                self.assertTrue(record['reference']['original_pddl_actions_audited'])
                # Strict JSON, including cyclic infinity, and original domain identity.
                self.assertEqual(json.loads((output/'generation.json').read_text()),result)
                self.assertEqual((output/'domain.pddl').read_bytes(),DOMAIN.read_bytes())

    def test_no_unchecked_costs_overwrites_or_partial_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            a=generate(root/'a',width=5,height=6,stages=2)
            b=generate(root/'b',width=5,height=6,stages=2)
            self.assertEqual(a,b)
            self.assertIsNone(a['instances'][0]['front'])
            self.assertEqual(a['instances'][0]['reference'],{'status':'not_evaluated'})
            for source,digest in a['sources'].items():
                self.assertEqual(hashlib.sha256(Path(source).read_bytes()).hexdigest(),digest)
            for output in (root/'a',root/'b'):
                p=output/(a['instances'][0]['instance']+'.pddl')
                self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),a['instances'][0]['pddl_sha256'])
            with self.assertRaises(FileExistsError):generate(root/'a',width=3,height=4,stages=1)
            with self.assertRaises(RuntimeError):generate(root/'failed',width=3,height=4,stages=1,verify=True,max_nodes=1)
            self.assertFalse((root/'failed').exists())
            for w,h,k in ((1,4,1),(3,2,1),(3,4,0),(True,4,1),(3,4,1.5)):
                with self.assertRaises(ValueError):generate(root/'invalid',width=w,height=h,stages=k)
                self.assertFalse((root/'invalid').exists())
            for seconds in (0,-1,float('nan'),float('inf'),True):
                with self.assertRaises(ValueError):
                    generate(root/'invalid',width=3,height=4,stages=1,oracle_seconds=seconds)
            with self.assertRaises(ValueError):compose_rooms([])


if __name__=='__main__':unittest.main()
