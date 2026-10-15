import json
import unittest
from pathlib import Path

from analysis.open_room_certificate import certificate
from analysis.reachable_policy_oracle import exact_front
from analysis.serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake import DOMAIN,label,render
from experiment_support.benchmark_generators.frozenlake_open_rooms import grid as old_grid
from experiment_support.benchmark_generators.frozenlake_open_followup import grid
from experiment_support.benchmark_generators.frozenlake_stages import grid_actions


class OpenRoomFollowupTests(unittest.TestCase):
    def test_exhaustive_local_certificate(self):
        result=certificate()
        self.assertEqual(result['assignments'],1179648)
        self.assertEqual(result['finite_cost_pairs'],[(5,16),(6,12),(6,14)])
        self.assertEqual(result['front'],[(5,16),(6,12)])
        self.assertEqual(result['minimum_any_path'],5)
        self.assertEqual(result['minimum_proper_best'],5)

    def test_fixed_inputs_against_original_pddl(self):
        base=Path('benchmarks/journal_tradeoffs/open_followup')
        data=json.loads((base/'generation.json').read_text())
        expected={'A':[(5,16),(6,12)],'B':[(6,19),(7,14)],
                  'AB':[(17,46),(18,41),(19,37)],
                  'AAAA':[(38+j,97-4*j) for j in range(5)]}
        for record in data['instances']:
            types=''.join(record['room_types'])
            self.assertEqual(render(grid(types)),(base/(record['instance']+'.pddl')).read_text())
            choices=original_actions(base/'domain.pddl',base/(record['instance']+'.pddl'))
            geometry=grid_actions(record)
            self.assertEqual({s:sorted(tuple(a['outcomes']) for a in values) for s,values in choices.items()},
                             {label(s):sorted(tuple(sorted(label(t) for t in outcomes)) for outcomes in values)
                              for s,values in geometry.items()})
            result=exact_front({s:[tuple(a['outcomes']) for a in values] for s,values in choices.items()},
                               label(record['start']),label(record['goal']),max_nodes=1500000,seconds=60)
            self.assertEqual(result['front'],expected[types])
            self.assertEqual(result['minimum_proper_best'],expected[types][0][0])
        self.assertEqual((base/'domain.pddl').read_bytes(),DOMAIN.read_bytes())

    def test_existing_all_A_geometry_and_interfaces(self):
        for k in (1,2,3,4):
            record=grid('A'*k);old=old_grid(k)
            for key in ('cells','start','goal','width','height','room_origins','stage_entries','stage_exits'):
                self.assertEqual(record[key],old[key])
        for types in ('A','AAAA','B','AB'):
            record=grid(types);A=grid_actions(record)
            for entry in record['stage_entries'][1:]:
                # Reaching an entry from the connector cannot slip through it:
                # outgoing room port is horizontal, incoming connector vertical.
                self.assertNotIn((entry[0],entry[1]+1),A)
            cells={(x,y):kind for x,y,kind in record['cells']}
            for (x,y),width in zip(record['room_origins'],record['room_widths']):
                core={(x+a,y+b) for a in range(width) for b in range(4)}
                contacts=set()
                for s in core:
                    if cells[s]!='ice':continue
                    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        t=s[0]+dx,s[1]+dy
                        if t not in core and cells.get(t)=='ice':contacts.add((s,t))
                self.assertEqual(contacts,{((x,y+1),(x-1,y+1)),((x+width-1,y+2),(x+width,y+2))})

    def test_slips_cannot_bypass_port_tips(self):
        for types in ('AAAA','AB'):
            record=grid(types);actions=grid_actions(record)
            start,goal=tuple(record['start']),tuple(record['goal'])
            cuts={tuple(p) for p in record['stage_entries']+record['stage_exits']} - {start,goal}
            for removed in cuts:
                pending=[start];seen={start}
                while pending:
                    source=pending.pop()
                    for outcomes in actions.get(source,()):
                        for target in outcomes:
                            if target!=removed and target not in seen:
                                seen.add(target);pending.append(target)
                self.assertNotIn(goal,seen,(types,removed))

    def test_heterogeneous_cost_tie_and_domination(self):
        points={(a[0]+b[0]+6,a[1]+b[1]+11) for a in ((5,16),(6,12)) for b in ((6,19),(7,14))}
        self.assertEqual(points,{(17,46),(18,42),(18,41),(19,37)})
        front=sorted(p for p in points if not any(q!=p and q[0]<=p[0] and q[1]<=p[1] for q in points))
        self.assertEqual(front,[(17,46),(18,41),(19,37)])
        for types in ('','C','AC'):
            with self.assertRaises(ValueError):grid(types)


if __name__=='__main__':
    unittest.main()
