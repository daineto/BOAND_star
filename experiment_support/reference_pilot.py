"""Bounded reference-generation jobs; failures remain visible in pilot reports."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import uuid

from .execution import atomic_json,stop_session

ROOT=Path(__file__).resolve().parents[1]


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sources():
    files=list((ROOT/'planner').rglob('*.py'))
    files=[p for p in files if not set(p.relative_to(ROOT/'planner').parts)&{'pddl','pyperplan','fondutils'}]
    files += [ROOT/'analysis/reference_replay.py',Path(__file__),ROOT/'experiment_support/external_job.py',
              ROOT/'experiment_support/execution.py']
    files += list((ROOT/'campaigns/osfond_reference_pilot').glob('*.py'))
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))}


def manifest(selection,directory,smoke=False):
    rows=selection['instances']
    if smoke:rows=[r for r in rows if r['selection_role']=='smallest' and r['domain'] in ('acrobatics','miner','zenotravel')]
    jobs=[]
    for row in rows:
        for mode in ('deterministic','robust'):
            folder=directory/row['domain']/row['instance']/mode
            command=[sys.executable,'-m','planner.reference_worker',
                     str(ROOT/row['reference_domain_path']),str(ROOT/row['reference_problem_path']),
                     '--mode',mode,'--output',str(folder/'reference.json')]
            jobs.append(dict(domain=row['domain'],instance=row['instance'],mode=mode,
                             folder=str(folder),command=command))
    return dict(schema_version=1,campaign='osfond_reference_pilot',version='1',
                profile='smoke' if smoke else 'reference-pilot',workers=4,memory_kb=6000000,
                timeout_seconds=60,cooperative_seconds=58,unit_original_cost=1,
                pythonhashseed='0',source_sha256=sources(),instances=rows,jobs=jobs,
                packages={p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')})


def run(selection,smoke=False):
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    directory=ROOT/'runs/osfond_reference_pilot'/(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    data=manifest(selection,directory,smoke)
    data['source_revision']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    data['native']=native_provenance();data['translator']=translator_provenance()
    files={}
    for row in data['instances']:
        for key in ('domain','problem','reference_domain','reference_problem'):
            path=row[key+'_path'];actual=digest(ROOT/path)
            if actual!=row[key+'_sha256']:raise ValueError('Frozen input hash mismatch')
            files[path]=actual
    data['input_sha256']=files
    atomic_json(directory/'manifest.json',data)
    environment=dict(os.environ);environment['PYTHONPATH']=str(ROOT)+os.pathsep+environment.get('PYTHONPATH','')
    lock=threading.Lock();active=set();cancelled=threading.Event()
    def job(item):
        folder=Path(item['folder']);folder.mkdir(parents=True)
        request=dict(folder=str(folder),command=item['command'],timeout_seconds=60,memory_kb=6000000)
        atomic_json(folder/'request.json',request)
        with (folder/'worker.log').open('w') as stream:
            with lock:
                if cancelled.is_set():return None
                p=subprocess.Popen([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'execution.json')],
                                   cwd=ROOT,env=environment,start_new_session=True,stdout=stream,stderr=stream)
                active.add(p.pid)
            try:code=p.wait()
            finally:
                stop_session(p.pid)
                with lock:active.discard(p.pid)
        if code!=0 or not (folder/'execution.json').exists():raise RuntimeError('Reference worker infrastructure failure')
        execution=json.loads((folder/'execution.json').read_text())
        result=json.loads((folder/'reference.json').read_text()) if (folder/'reference.json').exists() else {}
        available=result.get('reference') is not None and result.get('replayed') is True
        status=('optimal' if available and result.get('optimal') else 'incumbent' if available else
                'worker-error' if result.get('error') else
                ('no-acyclic-policy' if item['mode']=='robust' else 'classically-unsolvable')
                if result.get('complete') else 'unavailable-at-limit')
        if not available and not result.get('error') and execution.get('returncode') not in (0,124,137):
            status='execution-error'
        if not available and result.get('error')=='memory-error':status='unavailable-at-memory-limit'
        return dict(domain=item['domain'],instance=item['instance'],mode=item['mode'],status=status,
                    available=available,cost=result['reference']['cost'] if available else None,
                    optimal=result.get('optimal',False),complete=result.get('complete',False),
                    execution=execution,error=result.get('error'),
                    grounding_seconds=result.get('grounding_seconds'),search_seconds=result.get('search_seconds'),
                    counters=result.get('counters'))
    pool=ThreadPoolExecutor(max_workers=4)
    records=[]
    try:
        futures=[pool.submit(job,item) for item in data['jobs']]
        for future in as_completed(futures):
            row=future.result();records.append(row)
            atomic_json(directory/'progress.json',dict(finished=len(records),total=len(futures),records=records))
            print(f'{len(records)}/{len(futures)} {row["domain"]}/{row["instance"]} {row["mode"]}: {row["status"]} cost={row["cost"]}',flush=True)
    except BaseException:
        with lock:
            cancelled.set();pids=list(active)
        for pid in pids:stop_session(pid)
        for future in futures:future.cancel()
        atomic_json(directory/'status.json',dict(state='interrupted'))
        raise
    finally:pool.shutdown(wait=True,cancel_futures=True)
    if sources()!=data['source_sha256']:raise ValueError('Source changed during pilot')
    if any(digest(ROOT/p)!=h for p,h in files.items()):raise ValueError('Input changed during pilot')
    translator_provenance.cache_clear()
    if native_provenance()!=data['native'] or translator_provenance()!=data['translator']:raise ValueError('Backend changed')
    pairs=[]
    for row in data['instances']:
        found={r['mode']:r for r in records if r['domain']==row['domain'] and r['instance']==row['instance']}
        det,rob=found['deterministic'],found['robust']
        ratio=None
        if det['available'] and rob['available']:
            if det['optimal'] and rob['cost']<det['cost']:raise ValueError('Robust cost below deterministic optimum')
            ratio=str(__import__('fractions').Fraction(rob['cost'],det['cost'])) if det['cost'] else 'zero-deterministic-reference'
        pairs.append(dict(domain=row['domain'],instance=row['instance'],selection_role=row['selection_role'],
                          deterministic=det,robust=rob,incumbent_cost_ratio=ratio))
    report=dict(campaign='osfond_reference_pilot',version='1',jobs=len(records),pairs=pairs,
                available={mode:sum(r['available'] for r in records if r['mode']==mode) for mode in ('deterministic','robust')},
                optimal={mode:sum(r['optimal'] for r in records if r['mode']==mode) for mode in ('deterministic','robust')})
    if smoke:
        expected={('acrobatics','deterministic'):('optimal',2),('acrobatics','robust'):('no-acyclic-policy',None),
                  ('miner','deterministic'):('optimal',5),('zenotravel','deterministic'):('optimal',0),
                  ('zenotravel','robust'):('optimal',0)}
        for row in records:
            key=row['domain'],row['mode']
            if row['status'] in ('worker-error','execution-error'):raise ValueError('Reference smoke execution failed')
            if key in expected and (row['status'],row['cost'])!=expected[key]:
                raise ValueError(f'Reference smoke expectation failed: {key}')
    atomic_json(directory/'report.json',report);atomic_json(directory/'status.json',dict(state='finished'))
    print('Report:',directory/'report.json',flush=True)
    return directory,report
