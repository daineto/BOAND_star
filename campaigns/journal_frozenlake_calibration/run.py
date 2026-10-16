"""Generate and calibrate predeclared FrozenLake ladders; no frozen selection changes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time

from analysis.results import read_stats
from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER, provenance
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration
from experiment_support.benchmark_generators.frozenlake_family import generate
from experiment_support.benchmark_generators.frozenlake_corner_ports import predicted_front
from experiment_support.benchmark_generators.frozenlake_stage_scaling import predicted_front as staircase_front
from experiment_support.campaigns import digest
from experiment_support.execution import atomic_json, run_lock

ROOT = Path(__file__).resolve().parents[2]
CONFIGURATIONS = ('hmax', 'lmcut', 'PRP')
# Each axis starts from its easy end. Duplicate anchors run only once/configuration.
LADDERS = {
    'open-height': [('open-rooms', h, 1) for h in (5, 6, 7, 8)],
    'open-stages': [('open-rooms', 5, k) for k in (1, 2, 3, 4)],
    'bypass-height': [('corner-bypass', h, 1) for h in (4, 6, 8, 10)],
    'bypass-stages': [('corner-bypass', 4, k) for k in (1, 2, 3, 4)],
}

FOLLOWUP_LADDERS = {
    'open-height4-stages': [('open-rooms', 4, k) for k in (1, 2, 3, 4)],
    'bypass-intermediate-height': [('corner-bypass', h, 1) for h in (5, 7, 9)],
    'staircase-stages': [('staircase', 6, k) for k in (3, 4, 6, 8, 10)],
}


def key(case):
    family, height, stages = case
    return f'{family}-n{height}-k{stages}' if family == 'staircase' else f'{family}-h{height}-k{stages}'


def expected(case):
    family, height, stages = case
    if family == 'corner-bypass':
        return predicted_front(height, stages)
    if family == 'staircase':
        return [list(pair) for pair in staircase_front(stages, height)]
    return [[12*stages-6+j, (30 if height == 4 else 31)*stages-11-5*j] for j in range(stages+1)]


def prepare(directory, prior=None, definition=1):
    directory.mkdir(parents=True, exist_ok=False)
    ladders = LADDERS if definition == 1 else FOLLOWUP_LADDERS
    if prior and definition != 1:
        raise ValueError('Reuse is only supported for the original definition')
    cases = list(dict.fromkeys(c for ladder in ladders.values() for c in ladder))
    entries = {}
    for case in cases:
        family, height, stages = case
        parameters = dict(size=height, stages=stages) if family == 'staircase' else dict(height=height, stages=stages)
        if family == 'open-rooms':
            parameters['width'] = 5
        folder = directory/'inputs'/key(case)
        metadata = generate(folder, family, **parameters)
        instance = metadata['instances'][0]
        entries[key(case)] = {'case': case, 'geometry': instance, 'expected_front': expected(case),
                             'domain_path': str(folder/'domain.pddl'),
                             'problem_path': str(folder/(instance['instance']+'.pddl')),
                             'domain_sha256': digest(folder/'domain.pddl'),
                             'problem_sha256': instance['pddl_sha256']}
    if prior:
        old = json.loads((prior/'manifest.json').read_text())
        if old['prp_provenance'] != provenance(DEFAULT_PLANNER):
            raise ValueError('Cannot reuse changed PRP')
        for identity, entry in entries.items():
            for field in ('domain_sha256','problem_sha256'):
                if entry[field] != old['inputs'][identity][field]:
                    raise ValueError('Cannot reuse changed inputs')
        for relative, sha in old['source_sha256'].items():
            if relative.startswith('planner/') and digest(ROOT/relative) != sha:
                raise ValueError('Cannot reuse changed planner')
    sources = sorted({*ROOT.joinpath('planner').glob('*.py'),
                      *ROOT.joinpath('experiment_support/benchmark_generators').glob('frozenlake*.py'),
                      *Path(__file__).parent.glob('*.py'),
                      *(ROOT/p for p in ('experiment_support/external_job.py','analysis/replay_job.py',
                                        'analysis/prp_replay.py','analysis/results.py','analysis/frozenlake_replay_job.py',
                                        'analysis/serial_tradeoff_oracle.py','analysis/frozenlake_tradeoffs.py'))})
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in sources}
    manifest = {'definition': definition, 'runner_revision': 4, 'reuse_prior_run': str(prior) if prior else None, 'timeout_seconds': 600, 'memory_kb': 6000000,
                'workers': 3, 'seed': 0, 'repetitions': 1,
                'selection': 'Predeclared adaptive calibration, not a finalized benchmark',
                'stop_rule': 'Per configuration/axis, skip larger cases after two consecutive resource failures; correctness failures abort.',
                'ladders': {axis: [key(c) for c in cases] for axis, cases in ladders.items()},
                'configurations': CONFIGURATIONS, 'inputs': entries,
                'prp_flags': ExternalConfiguration().flags,
                'prp_provenance': provenance(DEFAULT_PLANNER),
                'revision': subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                'source_sha256': hashes}
    atomic_json(directory/'manifest.json', manifest)
    for relative in hashes:
        target = directory/'source'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/relative).read_bytes())
    return manifest


def job(directory, configuration, entry, prior=None):
    identity = entry.get('identity', key(entry['case']))
    folder = directory/'jobs'/configuration/identity
    reused = prior/'jobs'/configuration/identity if prior else None
    if reused and (reused/'execution.json').exists():
        shutil.copytree(reused, folder)
    else:
        folder.mkdir(parents=True)
        reused = None
    domain, problem = entry['domain_path'], entry['problem_path']
    timeout_seconds = entry.get('timeout_seconds',600)
    if configuration == 'PRP':
        command = [str(DEFAULT_PLANNER), domain, problem, *ExternalConfiguration().flags[:-1], str(timeout_seconds)]
    else:
        command = [sys.executable, str(ROOT/'planner/planner.py'), domain, problem, str(folder),
                   '-m','bw','-ch',configuration,'-bh','MinSum','-wh','MaxSum','-sh','Delta',
                   '-s','largestg','--backend','downward-direct']
    request = {'folder': str(folder), 'command': command, 'timeout_seconds': timeout_seconds, 'memory_kb': 6000000}
    if not reused:
        atomic_json(folder/'request.json', request)
    env = dict(os.environ, BOAND_TIMING_EVENTS='1', PYTHONPATH=str(ROOT), PYTHONHASHSEED='0')
    if not reused:
        subprocess.run([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),
                        str(folder/'execution.json')], env=env, check=True)
    execution = json.loads((folder/'execution.json').read_text())
    row = {'configuration': configuration, 'instance': identity, 'execution': execution,
           'expected_front': entry['expected_front'], 'folder': str(folder), 'reused_from': str(reused) if reused else None}
    replay = {'domain_path': domain, 'problem_path': problem, 'folder': str(folder), 'memory_kb': 6000000}
    if configuration != 'PRP':
        files = list(folder.glob('*.stats'))
        stats = read_stats(files[0]) if files else ()
        solutions = [s for s in stats if s['best'] != -1]
        row.update(stats=stats, complete=bool(stats and stats[-1]['best'] == -1),
                   costs=[[s['best'],s['worst']] for s in solutions])
        policies = sorted(folder.glob('*.boand.*.out'))
        if len(policies) != len(solutions):
            raise ValueError(f'Export/statistics mismatch: {folder}')
        replay['policies'] = [[str(p),[s['best'],s['worst']]] for p,s in zip(policies,solutions)]
        if row['complete'] and entry.get('check_expected_front',True) and sorted(row['costs']) != sorted(entry['expected_front']):
            raise ValueError(f'Incorrect completed front: {folder}')
        module = entry.get('replay_module') or ('analysis.frozenlake_replay_job' if entry.get('original_pddl_replay') or entry['case'][0] == 'staircase' else 'analysis.replay_job')
        has_export = bool(policies)
    else:
        module, has_export = 'analysis.prp_replay', (folder/'policy.out').exists()
    if has_export:
        atomic_json(folder/'replay-request.json', replay)
        with (folder/'replay.log').open('w') as log:
            code = subprocess.run(['timeout','--kill-after=5','120',sys.executable,'-m',module,
                                   str(folder/'replay-request.json'),str(folder/'validation.json')],
                                  env=env, stdout=log, stderr=log).returncode
        validation = json.loads((folder/'validation.json').read_text()) if (folder/'validation.json').exists() else {'status':'replay_failed','returncode':code}
        if configuration != 'PRP' and validation['status'] != 'valid':
            raise ValueError(f'BOAND replay failed: {folder}: {validation}')
    else:
        validation = {'status':'no_policy'}
    row['validation'] = validation
    stderr = (folder/'stderr.log').read_text()
    python_memory_error = execution['returncode'] != 0 and any(line.strip() == 'MemoryError' for line in stderr.splitlines())
    row['termination'] = 'memory_error' if python_memory_error else execution['termination']
    row['resource_failure'] = row['termination'] in ('timeout','memory_error')
    if configuration != 'PRP' and not row['complete'] and not row['resource_failure']:
        raise ValueError(f'Unexpected BOAND failure: {folder}')
    if configuration == 'PRP' and validation['status'] == 'valid':
        b,w = validation['best'],validation['worst']
        row['costs'] = [[b,w]]
        row['dominated'] = any(x <= b and y <= w and (x < b or y < w) for x,y in entry['expected_front'])
    atomic_json(folder/'measurement.json', row)
    print(configuration, row['instance'], round(execution['wall_seconds'],3),
          validation['status'], 'complete='+str(row.get('complete')), flush=True)
    return row


def worker(directory, configuration, manifest):
    rows, seen, skips = [], {}, []
    for axis, cases in manifest['ladders'].items():
        failures = 0
        for identity in cases:
            if failures >= 2:
                skips.append({'axis':axis,'instance':identity,'reason':'two consecutive resource failures'})
                continue
            if identity not in seen:
                seen[identity] = job(directory, configuration, manifest['inputs'][identity],
                                     **({'prior':Path(manifest['reuse_prior_run'])} if manifest.get('reuse_prior_run') else {}))
                rows.append(seen[identity])
                atomic_json(directory/f'{configuration}-measurements.json', rows)
            failures = failures+1 if seen[identity]['resource_failure'] else 0
    atomic_json(directory/f'{configuration}-skips.json', skips)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path, required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--definition',type=int,choices=(1,2),default=1)
    parser.add_argument('--reuse-prior-run',type=Path)
    args = parser.parse_args()
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Set PYTHONHASHSEED=0')
    manifest = prepare(args.directory.resolve(), args.reuse_prior_run.resolve() if args.reuse_prior_run else None, args.definition)
    print(args.directory.resolve(), flush=True)
    if args.dry_run:
        return
    with run_lock(args.directory):
        atomic_json(args.directory/'status.json', {'state':'running','started':datetime.now(timezone.utc).isoformat()})
        try:
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures = [pool.submit(worker,args.directory.resolve(),c,manifest) for c in CONFIGURATIONS]
                rows = [r for f in futures for r in f.result()]
            for relative, sha in manifest['source_sha256'].items():
                if digest(ROOT/relative) != sha:
                    raise ValueError(f'Source changed: {relative}')
            if provenance(DEFAULT_PLANNER) != manifest['prp_provenance']:
                raise ValueError('PRP changed')
            for entry in manifest['inputs'].values():
                for field in ('domain','problem'):
                    if digest(Path(entry[field+'_path'])) != entry[field+'_sha256']:
                        raise ValueError('Input changed')
            atomic_json(args.directory/'measurements.json', rows)
            atomic_json(args.directory/'status.json', {'state':'finished','jobs':len(rows)})
        except Exception as error:
            atomic_json(args.directory/'status.json', {'state':'failed','error':str(error)})
            raise


if __name__ == '__main__':
    main()
