import tempfile
import unittest
from pathlib import Path
from analysis.pddl_small_oracle import solve
from experiment_support.benchmark_generators.quality_families import generate, render, ROOT
from campaigns.journal_quality_calibration.run import CASES, ANCHORS
from campaigns.journal_quality_calibration.followup import CASES as FOLLOWUP


class QualityFamilyTests(unittest.TestCase):
    def test_known_fronts_and_original_domains(self):
        cases = [('responders',dict(distance=2,victims=1),[(1,6),(5,5)]),
                 ('tires',dict(detour=5,fallback=4),[(3,15),(4,9)]),
                 ('truck',dict(risky=3,safe=5),[(4,7),(5,5)])]
        with tempfile.TemporaryDirectory() as tmp:
            for family,params,front in cases:
                with self.subTest(family=family):
                    folder=Path(tmp)/family; m=generate(family,folder,**params)
                    self.assertEqual((folder/'domain.pddl').read_bytes(),(ROOT/'benchmarks/icaps2025'/m['domain']/'domain.pddl').read_bytes())
                    self.assertIsNone(m['reference_front'])
                    self.assertEqual(solve(m['domain_path'],m['problem_path'])['front'],front)
                    with self.assertRaises(FileExistsError):generate(family,folder,**params)

    def test_followup_selection(self):
        names=[render(f,**p)[0] for f,p in FOLLOWUP]
        self.assertEqual(len(names),17)
        self.assertEqual(len(set(names)),17)
        self.assertEqual({f:sum(x==f for x,p in FOLLOWUP) for f in ('responders','tires','truck','elevators')},dict(responders=6,tires=3,truck=4,elevators=4))
        original={render(f,**p)[0] for f,p in CASES}
        self.assertEqual(len(set(names)&original),3)

    def test_parameters_and_selection(self):
        for family,params in [('responders',dict(victims=0)),('tires',dict(detour=4,fallback=5)),
                              ('truck',dict(risky=2,safe=5)),('elevators',dict(width=6,shaft=4)),
                              ('responders',dict(victims=True)),('tires',dict(width=5))]:
            with self.subTest(family=family,params=params):
                with self.assertRaises(ValueError):render(family,**params)
        self.assertEqual(len(ANCHORS),4)
        self.assertTrue(all(anchor in CASES for anchor in ANCHORS))
        self.assertEqual(ANCHORS[-1],('elevators',dict(width=8,shaft=4,floors=2)))
        names=[render(f,**p)[0] for f,p in CASES]
        self.assertEqual(len(names),24);self.assertEqual(len(set(names)),24)
        self.assertEqual({f:sum(x==f for x,p in CASES) for f in ('responders','tires','truck','elevators')},dict(responders=6,tires=6,truck=6,elevators=6))


if __name__=='__main__':unittest.main()
