"""Join supplementary utility-sum results to matched main-campaign controls."""
import argparse
import json
from pathlib import Path
from analysis.osfond_heuristic_pilot import export
from campaigns.osfond_main.campaign import CAMPAIGN, VERSION
from experiment_support.execution import atomic_json
from experiment_support.osfond_calibration import sha

HEURISTICS = ('hmax', 'utility-sum', 'andor')


def combine(main, ablation, output):
    manifests, reports = [], []
    for directory, profile in ((main, 'paper'), (ablation, 'ablation')):
        m = json.loads((directory/'manifest.json').read_text())
        r = json.loads((directory/'report.json').read_text())
        if ((m['campaign'], m['profile']) != (CAMPAIGN, profile) or m['version'] not in ('1','2')
                or (r['campaign'], r['version']) != (CAMPAIGN, m['version'])
                or json.loads((directory/'status.json').read_text())['state'] != 'finished'):
            raise ValueError('Require finished main and supplementary runs of this definition')
        actual = [(x['domain'], x['instance'], x['budget'], x['heuristic']) for x in r['records']]
        expected = [(x['domain'], x['instance'], x['budget'], x['heuristic']) for x in m['jobs']]
        if sorted(actual) != sorted(expected):
            raise ValueError('Report does not cover its complete job manifest')
        manifests.append(m); reports.append(r)
    a, b = manifests
    if a['version']!=b['version'] or a.get('andor_lookahead')!=b.get('andor_lookahead'):
        raise ValueError('Main/ablation AND/OR settings or definitions differ')
    version=a['version']
    for key in ('workers', 'memory_kb', 'timeout_seconds', 'cooperative_whole_job_seconds',
                'selection_version', 'evaluation_selection_sha256', 'budget_semantics',
                'utility_seed', 'pythonhashseed', 'native', 'translator', 'packages', 'machine'):
        if a[key] != b[key]:
            raise ValueError(f'Unmatched ablation conditions: {key}')
    checked = {p for p in set(a['source_sha256']) | set(b['source_sha256'])
               if p.startswith('planner/') or p in (
                   'experiment_support/osfond_matched.py', 'experiment_support/external_job.py',
                   'experiment_support/execution.py')}
    if any(a['source_sha256'].get(p) != b['source_sha256'].get(p) for p in checked):
        raise ValueError('Planner/execution sources differ between runs')
    if any(a['input_sha256'].get(p) != h for p, h in b['input_sha256'].items()):
        raise ValueError('Frozen ablation inputs differ from main run')
    keys = {(r['domain'], r['instance'], r['budget']) for r in reports[1]['records']}
    records = [r for r in reports[0]['records'] if r['heuristic'] in ('hmax', 'andor')
               and (r['domain'], r['instance'], r['budget']) in keys] + reports[1]['records']
    if output.exists():
        raise ValueError('Choose a fresh output directory')
    evidence = output/'evidence'; evidence.mkdir(parents=True)
    atomic_json(evidence/'report.json', dict(campaign=CAMPAIGN, version=version, records=records,
        provenance=[dict(run=str(d.resolve()), report_sha256=sha(d/'report.json'),
                         manifest_sha256=sha(d/'manifest.json')) for d in (main, ablation)]))
    atomic_json(evidence/'status.json', dict(state='finished'))
    export(evidence, output/'tables', expected_campaign=(CAMPAIGN, version), heuristics=HEURISTICS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('main', type=Path)
    parser.add_argument('ablation', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    combine(args.main, args.ablation, args.output)
