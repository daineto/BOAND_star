"""Run the user-requested bounded exploratory depth study without planner edits."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from fractions import Fraction
import importlib.metadata
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

from analysis.osfond_depth_study import oracle_study, summarize
from campaigns.osfond_depth_study.campaign import (CAMPAIGN, VERSION, DEPTHS, REPETITIONS,
    WORKERS, MEMORY_KB, WHOLE_SECONDS, SEARCH_SECONDS, ORACLE_TASKS, ORACLE_SEED, CASES)
from campaigns.osfond_full_suite.selection import load_selection
from experiment_support.execution import atomic_json, stop_session
from experiment_support.osfond_calibration import ROOT, sha
from experiment_support.reference_pilot import sources as planner_sources


def sources():
    paths=[Path(__file__),ROOT/'analysis/osfond_depth_study.py',
           ROOT/'analysis/osfond_heuristic_candidates.py',ROOT/'analysis/osfond_replay.py',
           ROOT/'analysis/osfond_matched.py',ROOT/'campaigns/osfond_full_suite/selection.py',
           ROOT/'campaigns/osfond_full_suite/evaluation-selection-v2.json',
           *sorted((ROOT/'campaigns/osfond_depth_study').glob('*.py'))]
    return dict(planner_sources(),**{str(p.relative_to(ROOT)):sha(p) for p in paths})


def manifest(directory,smoke=False):
    selection=load_selection()
    lookup={(r['domain'],r['instance']):r for r in selection['instances']}
    cases=(CASES[1],CASES[6]) if smoke else CASES
    depths=(0,2,4) if smoke else DEPTHS
    repeats=1 if smoke else REPETITIONS
    jobs=[]; inputs={selection['source_manifest']:selection['source_manifest_sha256']}
    for repetition in range(repeats):
        for i,(domain,instance,level) in enumerate(cases):
            row=lookup[domain,instance]
            budget=next(b['budget'] for b in row['budgets'] if level in b['levels'])
            for k in ('domain','problem'):
                p=row[k+'_path'];h=row[k+'_sha256']
                if sha(ROOT/p)!=h:raise ValueError('Frozen input changed')
                inputs[p]=h
            shift=(repetition+i)%len(depths)
            for d in depths[shift:]+depths[:shift]:
                folder=directory/f'repeat{repetition}'/domain/instance/f'depth{d}'
                jobs.append(dict(domain=domain,instance=instance,budget=budget,level=level,
                    depth=d,repetition=repetition,folder=str(folder),
                    command=[sys.executable,'-m','planner.osfond',str(ROOT/row['domain_path']),
                             str(ROOT/row['problem_path']),'--budget',str(budget),'--heuristic','andor',
                             '--lookahead-depth',str(d),'--grounder','downward-direct',
                             '--timeout',str(SEARCH_SECONDS),'--output',str(folder/'result.json')]))
    return dict(campaign=CAMPAIGN,version=VERSION,profile='smoke' if smoke else 'study',
        depths=list(depths),repetitions=repeats,workers=WORKERS,memory_kb=MEMORY_KB,
        timeout_seconds=WHOLE_SECONDS,search_seconds=SEARCH_SECONDS,
        source_sha256=sources(),input_sha256=inputs,jobs=jobs,
        note='Exploratory eight-query diagnostic. Depth zero is utility-sum. Search deadline excludes preprocessing; external time includes it. Configuration order rotates by case and repetition.')


def collect(item):
    folder=Path(item['folder'])
    execution=json.loads((folder/'execution.json').read_text())
    code=execution['returncode']
    path=folder/'result.json'
    result=json.loads(path.read_text()) if path.exists() else {}
    if code not in (0,2,124,137):raise ValueError(f'Worker failed ({code}): {folder}')
    if code in (0,2) and (not result or bool(result['complete'])!=(code==0)):
        raise ValueError(f'Missing/invalid completed worker result: {folder}')
    if result and (result['heuristic']!='andor-utility-loss-v1' or
                   result['lookahead_depth']!=item['depth'] or
                   result['budget']!=str(item['budget'])):
        raise ValueError('Depth/heuristic/budget provenance mismatch')
    answers=result.get('answers',[])
    if any(not a['replayed'] or Fraction(a['c_max'])>item['budget'] for a in answers):
        raise ValueError('Policy replay or feasibility failure')
    timing=result.get('timings',{});counters=result.get('counters',{})
    return dict(domain=item['domain'],instance=item['instance'],budget=item['budget'],
        depth=item['depth'],repetition=item['repetition'],complete=bool(result.get('complete')),
        status='complete' if result.get('complete') else 'search-limit' if result else 'external-time-limit',
        points=[[a['u_min'],a['u_max']] for a in answers],
        vectors=[[a[k] for k in ('c_min','c_max','u_min','u_max')] for a in answers],
        search_seconds=timing.get('search_including_heuristic_seconds'),
        preprocessing_seconds=timing.get('parsing_compilation_grounding_seconds'),
        setup_seconds=timing.get('heuristic_setup_seconds'),bound_seconds=timing.get('bound_evaluation_seconds'),
        expansions=counters.get('expansions'),generations=counters.get('generations'),
        cache=result.get('heuristic_cache'),wall_seconds=execution['wall_seconds'],
        peak_rss_kb=execution['peak_child_rss_kb'])


def run(smoke=False):
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    directory=ROOT/'runs'/CAMPAIGN/(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    data=manifest(directory,smoke)
    data.update(source_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                native=native_provenance(),translator=translator_provenance(),
                packages={p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')},
                machine=dict(hostname=platform.node(),platform=platform.platform(),cpus=os.cpu_count()),
                python=sys.version,pythonhashseed='0',controller_pid=os.getpid())
    atomic_json(directory/'manifest.json',data)
    atomic_json(directory/'status.json',dict(state='running'))
    print('Run:',directory,flush=True)
    started=time.monotonic();records=[];active=set();lock=threading.Lock();cancel=threading.Event()
    environment=dict(os.environ);environment['PYTHONPATH']=str(ROOT)+os.pathsep+environment.get('PYTHONPATH','')
    def job(item):
        folder=Path(item['folder']);folder.mkdir(parents=True)
        atomic_json(folder/'request.json',dict(folder=str(folder),command=item['command'],
                    timeout_seconds=data['timeout_seconds'],memory_kb=data['memory_kb']))
        with (folder/'worker.log').open('w') as stream:
            with lock:
                if cancel.is_set():return None
                p=subprocess.Popen([sys.executable,'-m','experiment_support.external_job',
                    str(folder/'request.json'),str(folder/'execution.json')],cwd=ROOT,env=environment,
                    start_new_session=True,stdout=stream,stderr=stream)
                active.add(p.pid)
            try:p.wait()
            finally:
                stop_session(p.pid)
                with lock:active.discard(p.pid)
        if p.returncode!=0:raise ValueError('External execution infrastructure failed')
        return collect(item)
    try:
        oracle=oracle_study(10 if smoke else ORACLE_TASKS,ORACLE_SEED)
        atomic_json(directory/'oracle.json',oracle)
        print('Oracle checks passed:',oracle['budget_cases'],'budget cases',flush=True)
        with ThreadPoolExecutor(max_workers=data['workers']) as pool:
            futures=[pool.submit(job,j) for j in data['jobs']]
            try:
                for future in as_completed(futures):
                    row=future.result();records.append(row)
                    atomic_json(directory/'progress.json',dict(finished=len(records),total=len(futures),records=records))
                    print(f'{len(records)}/{len(futures)} {row["domain"]}/{row["instance"]} depth={row["depth"]} repeat={row["repetition"]}: {row["status"]}',flush=True)
            except BaseException:
                with lock:cancel.set();pids=list(active)
                for pid in pids:stop_session(pid)
                for f in futures:f.cancel()
                raise
        if sources()!=data['source_sha256'] or any(sha(ROOT/p)!=h for p,h in data['input_sha256'].items()):
            raise ValueError('Study source/input changed')
        translator_provenance.cache_clear()
        if native_provenance()!=data['native'] or translator_provenance()!=data['translator'] or {p:importlib.metadata.version(p) for p in data['packages']}!=data['packages']:
            raise ValueError('Backend/packages changed')
        summary=summarize(records,tuple(data['depths']),data['repetitions'])
        atomic_json(directory/'report.json',dict(campaign=CAMPAIGN,version=VERSION,
                    wall_seconds=time.monotonic()-started,summary=summary,records=records))
        atomic_json(directory/'status.json',dict(state='finished'))
        print('Report:',directory/'report.json',flush=True)
    except BaseException as error:
        atomic_json(directory/'status.json',dict(state='failed',error=f'{type(error).__name__}: {error}'))
        raise
    return directory


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run',action='store_true');parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    if args.dry_run:print(json.dumps(manifest(Path('/RUN'),args.smoke),indent=2))
    else:run(args.smoke)
