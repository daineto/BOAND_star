"""Frozen validation selection, exact scalar/joint expectations and failures."""
import copy
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import time
import unittest
import sys
from unittest.mock import patch

from analysis.osfond_results import check_record
from campaigns.osfond_icaps2027.campaign import CAMPAIGN, QueryConfiguration
from campaigns.osfond_icaps2027.heuristic_campaign import CAMPAIGN as HEURISTIC_CAMPAIGN
from campaigns.osfond_icaps2027.baseline_campaign import CAMPAIGN as BASELINE_CAMPAIGN
from experiment_support.campaigns import digest, input_path, read_instances
from experiment_support.osfond_campaign import manifest, run_smoke
from planner.osfond import RobustQuery, search, repeated_constrained_search
from planner.osfond.__main__ import result_record
from planner.osfond.parsing import load_pddl_task
from tests.test_osfond_search import enumerated_policies, dominates


class OSFONDCampaignTests(unittest.TestCase):
    def test_baseline_definition_matches_joint_inputs_heuristics_and_limits(self):
        data = manifest(BASELINE_CAMPAIGN, Path('/RUN'))
        control = manifest(HEURISTIC_CAMPAIGN, Path('/RUN'))
        self.assertEqual(data['campaign']['version'], '3')
        self.assertEqual(len(data['jobs']), 32)
        self.assertEqual(data['instances'], control['instances'])
        for key in ('workers', 'timeout_seconds', 'memory_kb'):
            self.assertEqual(data[key], control[key])
        for job in data['jobs']:
            config = BASELINE_CAMPAIGN.configurations[job['label']]
            self.assertEqual(config.utilities, 'both')
            if config.algorithm == 'joint':
                self.assertIn(job, control['jobs'])
            else:
                command = job['command']
                self.assertEqual(command[command.index('--algorithm')+1], 'repeated')
                counterpart = BASELINE_CAMPAIGN.configurations[job['label'].removesuffix(' repeated')]
                self.assertEqual((config.heuristic, config.lookahead_depth, config.grounder, config.timeout),
                                 (counterpart.heuristic, counterpart.lookahead_depth,
                                  counterpart.grounder, counterpart.timeout))

    def test_validator_rejects_wrong_algorithm_and_missing_final_scalar_certificate(self):
        entry = read_instances(CAMPAIGN, 'smoke')[1]
        task, budget = load_pddl_task(input_path(entry['domain_path']), input_path(entry['problem_path']))
        config = QueryConfiguration('both', 'hmax', grounder='pyperplan', algorithm='repeated')
        result = repeated_constrained_search(task, RobustQuery(budget), heuristic='hmax')
        record = json.loads(json.dumps(result_record(task, result, 0)))
        expected = [['1', '1', '13', '103']]
        self.assertEqual(check_record(record, expected, task, config, entry)['policies'], 1)
        variants = []
        bad = copy.deepcopy(record); bad['algorithm'] = 'joint-frontier-v1'; variants.append(bad)
        bad = copy.deepcopy(record); bad['rounds'].pop(); variants.append(bad)
        bad = copy.deepcopy(record); bad['rounds'][-1]['status'] = 'incomplete'; variants.append(bad)
        bad = copy.deepcopy(record); bad['rounds'][-1]['loss_min_lt'] = 'wrong'; variants.append(bad)
        bad = copy.deepcopy(record); bad['rounds'][0]['vector'][0] = '999'; variants.append(bad)
        for bad in variants:
            with self.assertRaises(ValueError):
                check_record(bad, expected, task, config, entry)

    def test_opt_in_heuristic_definition_preserves_selection_and_original_jobs(self):
        original = manifest(CAMPAIGN, Path('/RUN'))
        expanded = manifest(HEURISTIC_CAMPAIGN, Path('/RUN'))
        self.assertEqual(expanded['campaign']['version'], '2')
        self.assertEqual(expanded['instances'], original['instances'])
        self.assertEqual(len(expanded['jobs']), 48)
        self.assertTrue(all(job in expanded['jobs'] for job in original['jobs']))
        for key in ('workers', 'timeout_seconds', 'memory_kb'):
            self.assertEqual(expanded[key], original[key])
        andor = [job for job in expanded['jobs'] if 'andor' in job['label']]
        self.assertEqual(len(andor), 12)
        for job in andor:
            flags = job['command']
            self.assertEqual(flags[flags.index('--lookahead-depth')+1], '2')

    def test_validator_checks_new_heuristic_and_depth_provenance(self):
        entry = read_instances(CAMPAIGN, 'smoke')[1]
        task, budget = load_pddl_task(input_path(entry['domain_path']), input_path(entry['problem_path']))
        for heuristic in ('utility-sum', 'andor'):
            depth = 1 if heuristic == 'andor' else None
            config = QueryConfiguration('both', heuristic, grounder='pyperplan', lookahead_depth=depth)
            result = search(task, RobustQuery(budget), heuristic=heuristic, lookahead_depth=depth)
            record = json.loads(json.dumps(result_record(task, result, 0)))
            self.assertEqual(check_record(record, [['1', '1', '13', '103']], task, config, entry)['policies'], 1)
            for key, value in (('lookahead_depth', 7), ('loss_bounds_version', 'unknown'), ('heuristic', 'blind-v1')):
                bad = copy.deepcopy(record); bad[key] = value
                with self.assertRaises(ValueError):
                    check_record(bad, [['1', '1', '13', '103']], task, config, entry)

    def test_fixed_manifests_commands_and_resource_limits(self):
        data = manifest(CAMPAIGN, Path('/RUN'))
        self.assertEqual(data, manifest(CAMPAIGN, Path('/RUN')))
        self.assertEqual(len(data['jobs']), 24)
        self.assertEqual((data['workers'], data['memory_kb'], data['timeout_seconds']), (4, 6000000, 30))
        self.assertEqual(data['scope'], 'analytical-validation-only')
        self.assertEqual(set(CAMPAIGN.profiles), {'smoke'})
        for job in data['jobs']:
            self.assertIn('planner.osfond', job['command'])
            self.assertIn('downward-direct', job['command'])
        self.assertEqual(len({entry['domain_path'] for entry in data['instances']}), 1)
        for entry in data['instances']:
            p = input_path(entry['problem_path'])
            metadata = p.parent.parent/'metadata'/f'{p.stem}.json'
            record = json.loads(metadata.read_text())
            self.assertEqual(record['problem_sha256'], digest(p))
            self.assertEqual(record['domain_sha256'], entry['domain_sha256'])

    def test_all_expected_results_match_independent_stationary_policy_enumeration(self):
        expected = json.loads(CAMPAIGN.instance_manifest.with_name('expected.json').read_text())
        for entry in read_instances(CAMPAIGN, 'smoke'):
            task, budget = load_pddl_task(input_path(entry['domain_path']), input_path(entry['problem_path']))
            self.assertEqual(task.maximum_utility, 163)
            feasible = {v for v in enumerated_policies(task) if v[1] <= budget}
            for mode in ('both', 'umin', 'umax'):
                query = RobustQuery(budget, ('umin', 'umax') if mode == 'both' else (mode,))
                vectors = [tuple(Fraction(v) for v in row)
                           for row in expected['outcomes'][f'{entry["domain"]}/{entry["instance"]}'][mode]]
                selected = {query.objectives(v) for v in feasible}
                front = {p for p in selected if not any(dominates(q, p) for q in selected)}
                actual = set()
                for cmin, cmax, umin, umax in vectors:
                    v = cmin, cmax, 163-umin, 163-umax
                    self.assertIn(v, feasible)
                    self.assertFalse(any(dominates(other, v) for other in feasible))
                    actual.add(query.objectives(v))
                self.assertEqual(actual, front)

    def test_validator_replays_policies_and_rejects_incomplete_or_altered_artifacts(self):
        entry = read_instances(CAMPAIGN, 'smoke')[1]
        task, budget = load_pddl_task(input_path(entry['domain_path']), input_path(entry['problem_path']))
        result = search(task, RobustQuery(budget), heuristic='hmax')
        record = json.loads(json.dumps(result_record(task, result, 0)))
        config = QueryConfiguration('both', 'hmax', grounder='pyperplan')
        expected = [['1', '1', '13', '103']]
        self.assertEqual(check_record(record, expected, task, config, entry)['policies'], 1)
        variants = []
        bad = copy.deepcopy(record); bad['complete'] = False; variants.append(bad)
        bad = copy.deepcopy(record); bad['input']['problem_sha256'] = 'bad'; variants.append(bad)
        bad = copy.deepcopy(record); bad['answers'][0]['policy'][0]['action'] = '(expensive)'; variants.append(bad)
        bad = copy.deepcopy(record); bad['answers'][0]['policy'] *= 2; variants.append(bad)
        for bad in variants:
            with self.assertRaises(ValueError):
                check_record(bad, expected, task, config, entry)

    def test_suite_timeout_cleans_up_workers_and_records_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)/'run'
            data = {'instances': [{'domain': 'validation', 'instance': 'x'}],
                    'jobs': [{'label': 'stall', 'domain': 'validation', 'instance': 'x', 'folder': str(directory/'stall'),
                             'command': [sys.executable, '-c', 'import time; time.sleep(20)']}]}
            expected = {'schema_version': 1, 'campaign_version': CAMPAIGN.version,
                        'cost_fields': ['c_min', 'c_max', 'u_min', 'u_max'],
                        'outcomes': {'validation/x': {}}}
            started = time.monotonic()
            with patch('experiment_support.osfond_campaign.manifest', return_value=data), \
                    patch.dict('os.environ', {'PYTHONHASHSEED': '0'}), self.assertRaises(TimeoutError):
                run_smoke(CAMPAIGN, expected, directory=directory, suite_seconds=.2)
            self.assertLess(time.monotonic()-started, 5)
            self.assertEqual(json.loads((directory/'status.json').read_text())['state'], 'failed')


if __name__ == '__main__':
    unittest.main()
