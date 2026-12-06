"""Reference A* reopening, native LM-cut optimality and explicit killed-worker states."""
from collections import Counter,deque
import json
from pathlib import Path
import random
import tempfile
import unittest
from experiment_support.osfond_suite import ROOT,collect,manifest
from planner.backends.downward import FactStateTask
from planner.reference_search import classical
from analysis.reference_replay import replay
from tests.test_reference_pilot import make_task


class ReferenceLMCutTests(unittest.TestCase):
    def test_astar_reopens_for_admissible_inconsistent_heuristic(self):
        edges={0:[1,2],1:[3],3:[4],2:[4],4:[5],5:[6]}
        calls=Counter()
        class Task:
            initial_state=0
            def evaluate(self,s):return 3 if s==2 else 0
            def goal_reached(self,s):return s==6
            def get_successor_states(self,s):
                calls[s]+=1
                return [(type('Operator',(),dict(name=f'{s}-{t}'))(),t) for t in edges.get(s,[])]
        result=classical(Task())
        self.assertTrue(result['optimal']);self.assertEqual(result['reference']['cost'],4)
        self.assertEqual(calls[4],2)

    def test_native_lmcut_matches_independent_bfs_and_replay(self):
        rng=random.Random(8261)
        for _ in range(25):
            edges={s:[sorted({rng.randrange(4),rng.randrange(4)}) for _ in range(2)] for s in range(4)}
            grounded=make_task(edges)
            seen={grounded.initial_state};todo=deque([(grounded.initial_state,0)]);expected=None
            while todo:
                state,d=todo.popleft()
                if grounded.goal_reached(state):expected=d;break
                for _,child in grounded.get_successor_states(state):
                    if child not in seen:seen.add(child);todo.append((child,d+1))
            result=classical(FactStateTask(grounded,'lmcut'))
            self.assertTrue(result['complete'])
            self.assertEqual(result['reference']['cost'] if result['reference'] else None,expected)
            if expected is not None:self.assertEqual(replay(grounded,result),expected)

    def test_external_kill_is_not_inferred_unsolvability(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as tmp:
            folder=Path(tmp);(folder/'execution.json').write_text(json.dumps(dict(returncode=-9,wall_seconds=12)))
            row=collect(dict(folder=tmp,stage='reference',domain='test',instance='p1'))
            self.assertEqual(row['status'],'unresolved-external-kill')
            self.assertIsNone(row['reference']['cost']);self.assertFalse(row['reference']['optimal'])

    def test_recovery_keeps_248_audits_and_38_certificates(self):
        data=json.loads((ROOT/'benchmarks/osfond/reference_full_v1/selection.json').read_text())
        old=ROOT/'runs/osfond_full_suite/2026-12-06T19-44-02Z-3e7326c1'
        if not old.exists():self.skipTest('Historical recovery artifact not available on this checkout')
        m=manifest(data,Path('/RUN'),workers=2,recover_from=old)
        self.assertEqual(m['version'],'2');self.assertEqual(m['workers'],2)
        self.assertEqual(len(m['recovered_constructions']),248)
        self.assertEqual(len(m['cached_references']),38)
        self.assertEqual(len(m['jobs']),210)
        self.assertTrue(all(j['stage']=='reference' and j['command'][j['command'].index('--heuristic')+1]=='lmcut' for j in m['jobs']))

if __name__=='__main__':unittest.main()
