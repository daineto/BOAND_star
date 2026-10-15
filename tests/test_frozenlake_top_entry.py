import tempfile
from pathlib import Path
import unittest
from analysis.frozenlake_top_entry_probe import room
from analysis.frozenlake_top_entry_certificate import certificate
from analysis.finite_policy_oracle import front
from analysis.reachable_policy_oracle import exact_front
from analysis.serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,label

class TopEntryRooms(unittest.TestCase):
    def test_original_pddl_potential_and_witness_certificates(self):
        for h in (4,5,6,7,8,12,20,40):
            with self.subTest(height=h):self.assertEqual(certificate(h)['front'],[((h+1)//2+4,h+9)])

    def test_small_cases_agree_with_full_policy_oracle(self):
        for h in (3,4,5):
            r=room(h)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'problem.pddl';p.write_text(render(r));a=original_actions(DOMAIN,p)
            actions={s:[tuple(x['outcomes']) for x in opts] for s,opts in a.items()}
            self.assertEqual(front(actions,label(r['start']),label(r['goal']))['front'],
                             exact_front(actions,label(r['start']),label(r['goal']))['front'])

    def test_inputs_reject_invalid_heights(self):
        for h in (True,2,4.5):
            with self.assertRaises(ValueError):room(h)
        with self.assertRaises(ValueError):certificate(3)

if __name__=='__main__':unittest.main()
