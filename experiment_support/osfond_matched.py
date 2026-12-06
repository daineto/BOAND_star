"""Matched isolated jobs; preserve resource-limited replayed incumbents."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

from analysis.osfond_matched import summarize, validate_record
from campaigns.osfond_matched_pilot.campaign import (ALGORITHMS, CAMPAIGN, VERSION,
    MEMORY_KB, PROFILES, SMOKE_DOMAINS, WORKERS)
from experiment_support.execution import atomic_json, stop_session
from experiment_support.osfond_calibration import ROOT, sha, sources as construction_sources


def sources():
    extra = [Path(__file__),ROOT/'analysis/osfond_matched.py',ROOT/'analysis/osfond_replay.py',
             *sorted((ROOT/'campaigns/osfond_matched_pilot').glob('*.py')),
             ROOT/'campaigns/osfond_matched_pilot/instances.json']
    return dict(construction_sources(),**{str(p.relative_to(ROOT)):sha(p) for p in extra})


def manifest(selection,directory,smoke=False):
    if selection.get('campaign') != CAMPAIGN or selection.get('version') != VERSION:
        raise ValueError('Wrong matched selection definition')
    profile = PROFILES['smoke' if smoke else 'pilot']
    rows = selection['instances']
    if smoke:
        rows = [r for r in rows if r['domain'] in SMOKE_DOMAINS and r['source_selection_role'] == 'smallest']
    jobs = []
    for i,row in enumerate(rows):
        for j,budget in enumerate(row['budgets']):
            order = ('joint','repeated') if (i+j)%2 == 0 else ('repeated','joint')
            for algorithm in order:
                folder = directory/row['domain']/row['instance']/f'budget{budget["budget"]}'/algorithm
                jobs.append(dict(domain=row['domain'],instance=row['instance'],algorithm=algorithm,
                    budget=budget['budget'],level=budget['level'],normalization=row['reference']['kind'],
                    initial_utility=str(row['initial_utility']),maximum_utility=str(row['maximum_utility']),
                    folder=str(folder),command=[sys.executable,'-m','planner.osfond.matched_worker',
                        str(ROOT/row['domain_path']),str(ROOT/row['problem_path']),
                        '--budget',str(budget['budget']),'--algorithm',algorithm,
                        '--cooperative-seconds',str(profile['cooperative_seconds']),
                        '--output',str(folder/'result.json')]))
    return dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,
        profile='smoke' if smoke else 'pilot',workers=WORKERS,memory_kb=MEMORY_KB,
        timeout_seconds=profile['whole_seconds'],cooperative_whole_job_seconds=profile['cooperative_seconds'],
        algorithms=ALGORITHMS,heuristic='katz-keyder-hmax-v1',grounder='downward-direct',
        checkpoint_version='replayed-frontier-v1',budget_semantics='cmax',utility_seed=0,
        pythonhashseed='0',source_sha256=sources(),instances=rows,jobs=jobs,
        order='Pairs interleaved; first algorithm alternates by task and budget index.')


def collect(item, *, heuristic='katz-keyder-hmax-v1'):
    folder = Path(item['folder'])
    execution = json.loads((folder/'execution.json').read_text())
    result = json.loads((folder/'result.json').read_text()) if (folder/'result.json').exists() else {}
    state = json.loads((folder/'worker-status.json').read_text()) if (folder/'worker-status.json').exists() else {}
    validate_record(result,item['algorithm'],item['budget'],heuristic)
    if result.get('stop_policy_replayed'):
        if (result['initial_utility'],result['maximum_utility']) != (item['initial_utility'],item['maximum_utility']):
            raise ValueError('Input utility metadata disagrees with independent replay')
    error = state.get('error')
    code = execution['returncode']
    status = ('worker-error' if state.get('state') == 'worker-error' else
              'memory-limit' if state.get('state') == 'memory-limit' else
              'time-limit' if code in (124,137) else
              'execution-error' if code != 0 or state.get('state') != 'finished' else
              'complete' if result.get('complete') else 'cooperative-limit')
    return dict(item,status=status,error=error,execution=execution,
        search_complete=status == 'complete',
        points=[[a['u_min'],a['u_max']] for a in result.get('answers',[])],
        vectors=[[a[k] for k in ('c_min','c_max','u_min','u_max')] for a in result.get('answers',[])],
        goal_counts=[[a['original_goals_min'],a['original_goals_max']] for a in result.get('answers',[])],
        stop_policy_replayed=result.get('stop_policy_replayed',False),timings=result.get('timings'),
        counters=result.get('counters'),rounds=result.get('rounds'),
        checkpoint_count=result.get('checkpoint_count',0),
        statistics_scope=('final-search-result' if result.get('checkpoint_final') else 'last-replayed-checkpoint'),
        snapshot_elapsed_seconds=result.get('elapsed_seconds'),
        checkpoint_seconds=result.get('checkpoint_replay_output_seconds'),
        first_search_policy_wall_seconds=result.get('first_search_policy_wall_seconds'))


def run(selection,selection_path,smoke=False, *, build_manifest=manifest,
        source_hashes=sources, collect_result=collect, summarize_results=summarize,
        smoke_check=None):
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Set PYTHONHASHSEED=0')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    directory = ROOT/'runs'/selection['campaign']/(
        datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    started = time.monotonic()
    data = build_manifest(selection,directory,smoke)
    data.update(source_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                python=sys.version,packages={p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')},
                native=native_provenance(),translator=translator_provenance())
    files = {str(selection_path.relative_to(ROOT)):sha(selection_path)}
    construction = ROOT/selection['construction_path']
    if sha(construction) != selection['construction_sha256']:
        raise ValueError('Source construction manifest changed')
    files[selection['construction_path']] = selection['construction_sha256']
    for row in data['instances']:
        for key in ('domain','problem'):
            path = row[key+'_path']
            if sha(ROOT/path) != row[key+'_sha256']:
                raise ValueError('Frozen matched input changed')
            files[path] = row[key+'_sha256']
    data['input_sha256'] = files
    atomic_json(directory/'manifest.json',data)
    atomic_json(directory/'status.json',dict(state='running',controller_pid=os.getpid()))
    print('Run:',directory,flush=True)
    environment = dict(os.environ);environment['PYTHONPATH'] = str(ROOT)+os.pathsep+environment.get('PYTHONPATH','')
    lock,active,cancelled = threading.Lock(),set(),threading.Event()
    def job(item):
        folder = Path(item['folder']);folder.mkdir(parents=True)
        request = dict(folder=str(folder),command=item['command'],timeout_seconds=data['timeout_seconds'],memory_kb=data['memory_kb'])
        atomic_json(folder/'request.json',request)
        with (folder/'worker.log').open('w') as stream:
            with lock:
                if cancelled.is_set():
                    return None
                p = subprocess.Popen([sys.executable,'-m','experiment_support.external_job',
                    str(folder/'request.json'),str(folder/'execution.json')],
                    cwd=ROOT,env=environment,start_new_session=True,stdout=stream,stderr=stream)
                active.add(p.pid)
            try:
                p.wait()
            finally:
                stop_session(p.pid)
                with lock:
                    active.discard(p.pid)
        if p.returncode != 0 or not (folder/'execution.json').exists():
            raise RuntimeError('Matched execution infrastructure failed')
        return collect_result(item)
    pool = ThreadPoolExecutor(max_workers=data['workers'])
    records,futures = [],[]
    try:
        futures = [pool.submit(job,item) for item in data['jobs']]
        for future in as_completed(futures):
            row = future.result();records.append(row)
            atomic_json(directory/'progress.json',dict(finished=len(records),total=len(futures),records=records))
            print(f'{len(records)}/{len(futures)} {row["domain"]}/{row["instance"]} B={row["budget"]} '
                  f'{row.get("heuristic",row["algorithm"])}: {row["status"]}, {len(row["points"])} policies',flush=True)
            key = row['domain'],row['instance'],row['budget']
            pair = [r for r in records if (r['domain'],r['instance'],r['budget']) == key]
            if len(pair) == len(data.get('heuristics',data['algorithms'])):
                summarize_results(pair)  # Fail early on a numerical contradiction.
            if row['status'] in ('worker-error','execution-error'):
                raise ValueError(f'Matched worker failed: {key}, {row["error"]}')
            if smoke and time.monotonic()-started > 60:
                raise TimeoutError('Matched smoke exceeded its 60-second suite deadline')
    except BaseException:
        with lock:
            cancelled.set();pids = list(active)
        for pid in pids:
            stop_session(pid)
        for future in futures:
            future.cancel()
        atomic_json(directory/'status.json',dict(state='interrupted'))
        raise
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
    if source_hashes() != data['source_sha256'] or any(sha(ROOT/p) != h for p,h in files.items()):
        raise ValueError('Source/input changed during matched execution')
    translator_provenance.cache_clear()
    if native_provenance() != data['native'] or translator_provenance() != data['translator']:
        raise ValueError('Backend changed during matched execution')
    if {p:importlib.metadata.version(p) for p in data['packages']} != data['packages']:
        raise ValueError('Python package versions changed during matched execution')
    summary,pairs = summarize_results(records)
    if smoke and smoke_check is not None:
        smoke_check(records)
        if time.monotonic()-started > 60:
            raise TimeoutError('Smoke exceeded its 60-second suite deadline')
    if smoke and smoke_check is None:
        expected = {('acrobatics',2):[['10','20']],('acrobatics',8):[['10','20']],
                    ('doors',2):[['0','10']],('doors',8):[['10','10']],
                    ('zenotravel',1):[['24','24']],('zenotravel',16):[['24','24']]}
        if any(r['status'] != 'complete' or r['points'] != expected[r['domain'],r['budget']] for r in records):
            raise ValueError('Matched smoke incomplete or exact utility mismatch')
        if time.monotonic()-started > 60:
            raise TimeoutError('Matched smoke exceeded its 60-second deadline')
    report = dict(campaign=data['campaign'],version=data['version'],summary=summary,pairs=pairs,records=records,
                  wall_seconds=time.monotonic()-started)
    atomic_json(directory/'report.json',report)
    atomic_json(directory/'status.json',dict(state='finished'))
    print('Report:',directory/'report.json',flush=True)
    return directory,report
