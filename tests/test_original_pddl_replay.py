from pathlib import Path
import tempfile
import unittest
from analysis.original_pddl_replay_job import replay
from experiment_support.benchmark_generators.domain_tradeoffs import problem

ROOT=Path(__file__).resolve().parents[1]


class OriginalReplayTests(unittest.TestCase):
    def test_omitted_irrelevant_facts_and_inapplicable_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);task=p/'problem.pddl';policy=p/'policy.out'
            task.write_text(problem('tiny','tire-truck','s g - location',
                                    ['car-at s','truck-at s','not-flattire','free g','car-road s g'],'(car-at g)'))
            # truck-at is original dynamic vocabulary, but invariant/irrelevant here.
            policy.write_text('If holds: (car-at s)/(not-flattire)\nExecute: (move-car-normal s g)\n\n')
            request={'domain_path':str(ROOT/'benchmarks/icaps2025/tireworld-truck/domain.pddl'),
                     'problem_path':str(task),'policies':[[str(policy),[1,1]]]}
            self.assertEqual(replay(request)['status'],'valid')
            task.write_text(problem('tiny','tire-truck','s g - location',
                                    ['car-at s','truck-at s','free g','car-road s g'],'(car-at g)'))
            # Omission cannot make a genuinely inapplicable action valid.
            policy.write_text('If holds: (car-at s)\nExecute: (move-car-normal s g)\n\n')
            with self.assertRaises(ValueError):replay(request)

    def test_complement_and_unsafe_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);task=p/'problem.pddl';policy=p/'policy.out'
            task.write_text(problem('tiny','tire-truck','s g - location t - tire',
                ['car-at s','truck-at s','initial-location s','tire-at t s','free g','car-road s g'],'(car-at g)'))
            policy.write_text('If holds: (car-at s)/(not_not-flattire)/(tire-at t s)\nExecute: (fix s t)\n\n'
                              'If holds: (car-at s)/(not-flattire)\nExecute: (move-car-normal s g)\n\n')
            request={'domain_path':str(ROOT/'benchmarks/icaps2025/tireworld-truck/domain.pddl'),
                     'problem_path':str(task),'policies':[[str(policy),[2,2]]]}
            # Complete observed-state keys include every retained positive fact.
            self.assertEqual(replay(request)['status'],'valid')
            policy.write_text('If holds: (car-at s)/(not_not-flattire)/(tire-at t s)\nExecute: (move-car-normal s g)\n\n')
            with self.assertRaises(ValueError):replay(request)

    def test_projection_still_rejects_improper_region(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);task=p/'problem.pddl';policy=p/'policy.out'
            task.write_text(problem('loop','first-response','s - location v - victim u - medical_unit',
                                    ['medical-unit-at u s','victim-at v s','victim-status v hurt'],
                                    '(victim-status v healthy)'))
            policy.write_text('If holds: (victim-at v s)\nExecute: (load-victim u s v)\n\n'
                              'If holds: (have-victim-in-unit v u)\nExecute: (unload-victim u s v)\n\n')
            request={'domain_path':str(ROOT/'benchmarks/icaps2025/mod_first_responders/domain.pddl'),
                     'problem_path':str(task),'policies':[[str(policy),[1,999999]]]}
            with self.assertRaisesRegex(ValueError,'improper'):replay(request)
