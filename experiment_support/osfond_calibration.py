"""Isolated bounded construction-pilot jobs with source/input verification."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import uuid

from analysis.osfond_calibration import summarize
from experiment_support.execution import atomic_json, stop_session
from experiment_support.reference_pilot import ROOT, sources as reference_sources


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sources():
    extra = [Path(__file__), ROOT/'analysis/osfond_calibration.py', ROOT/'analysis/osfond_construction_audit.py',
             *sorted((ROOT/'campaigns/osfond_construction_pilot').glob('*.py'))]
    return dict(reference_sources(), **{str(p.relative_to(ROOT)):sha(p) for p in extra})


def manifest(selection, directory, smoke=False):
    rows = selection['instances']
    if smoke:
        rows = [r for r in rows if r['seed'] == 0 and r['domain'] in ('acrobatics','doors','zenotravel')
                and r['source_selection_role'] == 'smallest']
    jobs = []
    reused = []
    for row in rows:
        for budget in row['budgets']:
            if smoke and budget['budget'] not in ((0,) if row['domain'] == 'zenotravel' else (1,2)):
                continue
            item = dict(domain=row['domain'], instance=row['instance'], seed=row['seed'],
                        profile=row['profile'], budget=budget['budget'], labels=budget['labels'],
                        normalization=row['reference']['kind'], initial_utility=str(row['initial_utility']),
                        maximum_utility=str(row['maximum_utility']))
            if row['identical_to_primary']:
                reused.append(item)
                continue
            folder = directory/row['domain']/row['instance']/f'seed{row["seed"]}'/f'budget{budget["budget"]}'
            item['folder'] = str(folder)
            item['command'] = [sys.executable, '-m', 'planner.osfond.calibration_worker',
                               str(ROOT/row['domain_path']), str(ROOT/row['problem_path']),
                               '--budget', str(budget['budget']), '--output', str(folder/'result.json')]
            jobs.append(item)
    return dict(schema_version=1, campaign='osfond_construction_pilot', version='1',
                profile='smoke' if smoke else 'calibration', workers=4, memory_kb=6000000,
                timeout_seconds=30, cooperative_whole_job_seconds=25, heuristic='katz-keyder-hmax-v1',
                algorithm='joint-frontier-v1', budget_semantics='cmax', pythonhashseed='0',
                source_sha256=sources(), instances=rows, jobs=jobs, identical_assignment_reuse=reused)


def run(selection, selection_path, smoke=False):
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Set PYTHONHASHSEED=0')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    directory = ROOT/'runs/osfond_construction_pilot'/(
        datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    data = manifest(selection, directory, smoke)
    data['python'] = sys.version
    data['packages'] = {p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')}
    data['source_revision'] = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    data['native'] = native_provenance();data['translator'] = translator_provenance()
    files = {str(selection_path.relative_to(ROOT)):sha(selection_path)}
    for row in data['instances']:
        for key in ('domain','problem'):
            path = row[key+'_path']
            if sha(ROOT/path) != row[key+'_sha256']:
                raise ValueError('Frozen construction changed')
            files[path] = row[key+'_sha256']
    data['input_sha256'] = files
    atomic_json(directory/'manifest.json', data)
    env = dict(os.environ);env['PYTHONPATH'] = str(ROOT)+os.pathsep+env.get('PYTHONPATH','')
    lock, active, cancelled = threading.Lock(), set(), threading.Event()
    def job(item):
        folder = Path(item['folder']);folder.mkdir(parents=True)
        request = dict(folder=str(folder),command=item['command'],timeout_seconds=30,memory_kb=6000000)
        atomic_json(folder/'request.json', request)
        with (folder/'worker.log').open('w') as stream:
            with lock:
                if cancelled.is_set():
                    return None
                p = subprocess.Popen([sys.executable,'-m','experiment_support.external_job',
                    str(folder/'request.json'),str(folder/'execution.json')],
                    cwd=ROOT,env=env,start_new_session=True,stdout=stream,stderr=stream)
                active.add(p.pid)
            try:
                code = p.wait()
            finally:
                stop_session(p.pid)
                with lock:
                    active.discard(p.pid)
        if code != 0 or not (folder/'execution.json').exists():
            raise RuntimeError('Calibration infrastructure failure')
        execution = json.loads((folder/'execution.json').read_text())
        result = json.loads((folder/'result.json').read_text()) if (folder/'result.json').exists() else {}
        error = result.get('error')
        status = ('memory-limit' if error == 'memory-error' else 'worker-error' if error else
                  'execution-error' if execution['returncode'] not in (0,124,137) else
                  'complete' if result.get('complete') else 'incomplete')
        if any(not a.get('replayed') for a in result.get('answers', [])):
            raise ValueError('Unreplayed calibration answer')
        if result.get('stop_policy_replayed') and result['initial_utility'] != item['initial_utility']:
            raise ValueError('Constructed initial utility disagrees with replay')
        if result.get('stop_policy_replayed') and result['maximum_utility'] != item['maximum_utility']:
            raise ValueError('Constructed utility upper bound disagrees with task')
        row = dict(item, status=status, execution=execution, error=error,
                   points=[[a['u_min'],a['u_max']] for a in result.get('answers',[])],
                   goal_counts=[[a['original_goals_min'],a['original_goals_max']]
                                for a in result.get('answers',[])],
                   timings=result.get('timings'), counters=result.get('counters'),
                   stop_policy_replayed=result.get('stop_policy_replayed',False))
        if row['status'] == 'complete' and not row['points']:
            raise ValueError('Complete finite-budget OS query lacks its feasible stop policy')
        return row
    pool = ThreadPoolExecutor(max_workers=4)
    records, futures = [], []
    try:
        futures = [pool.submit(job, item) for item in data['jobs']]
        for future in as_completed(futures):
            row = future.result();records.append(row)
            atomic_json(directory/'progress.json', dict(finished=len(records),total=len(futures),records=records))
            print(f'{len(records)}/{len(futures)} {row["domain"]}/{row["instance"]} '
                  f'seed{row["seed"]} B={row["budget"]}: {row["status"]}, {len(row["points"])} points',flush=True)
    except BaseException:
        with lock:
            cancelled.set();pids = list(active)
        for pid in pids:
            stop_session(pid)
        for future in futures:
            future.cancel()
        atomic_json(directory/'status.json', dict(state='interrupted'))
        raise
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
    if sources() != data['source_sha256'] or any(sha(ROOT/p) != h for p,h in files.items()):
        raise ValueError('Source/input changed during calibration')
    translator_provenance.cache_clear()
    if native_provenance() != data['native'] or translator_provenance() != data['translator']:
        raise ValueError('Backend changed during calibration')
    report = dict(campaign=data['campaign'],version='1',records=records,
                  summary=summarize(records),identical_assignment_reuse=data['identical_assignment_reuse'])
    if smoke and any(r['status'] != 'complete' for r in records):
        raise ValueError('Construction smoke requires every search to complete')
    if smoke:
        # Direct tiny-task witnesses/bounds: one Acro goal in one step; in
        # two steps the beam outcome determines the second. Doors needs two
        # moves, with the last door possibly closed. At B=0 only stop is legal.
        expected = {('acrobatics',1):[['10','10']], ('acrobatics',2):[['10','20']],
                    ('doors',1):[['0','0']], ('doors',2):[['0','10']],
                    ('zenotravel',0):[['20','20']]}
        for row in records:
            if row['points'] != expected[row['domain'],row['budget']]:
                raise ValueError('Construction smoke numerical expectation failed')
    atomic_json(directory/'report.json', report)
    atomic_json(directory/'status.json', dict(state='finished'))
    print('Report:',directory/'report.json',flush=True)
    return directory, report
