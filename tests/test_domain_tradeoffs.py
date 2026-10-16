from pathlib import Path
import tempfile
import unittest
from analysis.pddl_small_oracle import solve,graph
from experiment_support.benchmark_generators.domain_tradeoffs import all_candidates,problem,generate

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={'doors':[(2,float('inf')),(3,3)],'beam-walk':[(3,float('inf')),(4,7)],
          'chain-of-rooms':[(4,6),(5,5)],'elevators':[(2,float('inf')),(8,8)],
          'st_tires':[(3,12),(4,9)],'tireworld-truck':[(3,5),(4,4)],
          'mod_first_responders':[(1,5),(4,4)],'islands':[(2,2)],
          'tireworld':[(2,float('inf'))],'blocksworld-ex':[(2,2)]}


class DomainTradeoffTests(unittest.TestCase):
    def test_original_pddl_reference_fronts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for domain,name,text,scope in all_candidates():
                with self.subTest(domain=domain):
                    p=Path(tmp)/(name+'.pddl');p.write_text(text)
                    self.assertEqual(solve(ROOT/'benchmarks/icaps2025'/domain/'domain.pddl',p)['front'],EXPECTED[domain])

    def test_bounds_and_initial_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'problem.pddl';domain=ROOT/'benchmarks/icaps2025/islands/domain.pddl'
            p.write_text(problem('tiny','islands','s g - location',['person-at s','person-alive','road s g'],'(person-at s)'))
            self.assertEqual(solve(domain,p)['front'],[(0,0)])
            p.write_text(problem('tiny','islands','s a g - location',['person-at s','person-alive','road s a','road a g'],'(person-at g)'))
            with self.assertRaises(RuntimeError):graph(domain,p,max_states=1)

    def test_candidates_share_original_domains_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'generated';metadata=generate(output)
            self.assertEqual(len(metadata['instances']),13)
            self.assertEqual(len({r['domain'] for r in metadata['instances']}),10)
            for domain in EXPECTED:
                self.assertEqual((output/domain/'domain.pddl').read_bytes(),(ROOT/'benchmarks/icaps2025'/domain/'domain.pddl').read_bytes())
            with self.assertRaises(FileExistsError):generate(output)
