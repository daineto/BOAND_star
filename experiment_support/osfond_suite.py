"""Bounded full-suite construction, certified references and atomic final freeze."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
from fractions import Fraction
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

from campaigns.osfond_full_suite.campaign import (CAMPAIGN,VERSION,SOURCE_DATASET,TARGET_DATASET,
    PILOT_REFERENCE_RUN,MULTIPLIERS,ABSOLUTE_CONTROLS,WORKERS,MEMORY_KB,WHOLE_SECONDS,COOPERATIVE_SECONDS,
    SOURCE_VERSION,REFERENCE_HEURISTIC,LEGACY_REFERENCE_WORKER_SHA256)
from experiment_support.execution import atomic_json,stop_session
from experiment_support.reference_pilot import ROOT,digest,sources as reference_sources


def sources():
    extra=[Path(__file__),*sorted((ROOT/'campaigns/osfond_full_suite').glob('*.py')),
        ROOT/'analysis/osfond_construction_audit.py',ROOT/SOURCE_DATASET/'selection.json']
    return dict(reference_sources(),**{str(p.relative_to(ROOT)):digest(p) for p in extra})


def budgets(reference):
    cost=reference['cost']
    pairs=[(int(Fraction(v)*cost),v+'x') for v in MULTIPLIERS] if cost is not None and cost>0 else [(v,'absolute-'+str(v)) for v in ABSOLUTE_CONTROLS]
    grouped={}
    for value,label in pairs:grouped.setdefault(value,[]).append(label)
    return [dict(budget=b,levels=levels,level=' / '.join(levels)) for b,levels in grouped.items()]


def cached_references(rows):
    """Reuse only certified/replayed optima on byte-identical prepared inputs."""
    folder=ROOT/PILOT_REFERENCE_RUN
    if json.loads((folder/'status.json').read_text())['state']!='finished':raise ValueError('Pilot reference run unfinished')
    report=json.loads((folder/'report.json').read_text());manifest=json.loads((folder/'manifest.json').read_text())
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    if manifest['native']!=native_provenance() or manifest['translator']!=translator_provenance():return {}
    # Reuse the same mathematically validated search/replay implementations.
    checked=('planner/reference_search.py','planner/reference_pddl.py','analysis/reference_replay.py')
    if any(manifest['source_sha256'].get(p)!=digest(ROOT/p) for p in checked):return {}
    old_worker=manifest['source_sha256']['planner/reference_worker.py']
    if old_worker not in (digest(ROOT/'planner/reference_worker.py'),LEGACY_REFERENCE_WORKER_SHA256):return {}
    result={}
    for row in rows:
        found=next((p['deterministic'] for p in report['pairs'] if (p['domain'],p['instance'])==(row['domain'],row['instance'])),None)
        if not found or not (found['optimal'] and found['available'] and found['complete']):continue
        artifact=folder/row['domain']/row['instance']/'deterministic'/'reference.json'
        raw=json.loads(artifact.read_text())
        if not (raw.get('optimal') and raw.get('complete') and raw.get('replayed') and raw.get('reference') is not None):raise ValueError('Cached reference lacks certificate/replay')
        if any(raw[key+'_sha256']!=row['reference_'+key+'_sha256'] for key in ('domain','problem')):continue
        if raw['reference']['cost']!=found['cost']:raise ValueError('Cached cost differs from report')
        result[row['domain'],row['instance']]=dict(status='optimal',cost=found['cost'],optimal=True,replayed=True,
            origin='certified-pilot-reuse',artifact=str(artifact.relative_to(ROOT)),artifact_sha256=digest(artifact),
            report_path=str((folder/'report.json').relative_to(ROOT)),report_sha256=digest(folder/'report.json'),
            checked_source_sha256={p:manifest['source_sha256'][p] for p in checked},
            certificate_worker_sha256=old_worker,certificate_heuristic=raw['heuristic'])
    return result


def manifest(selection,directory,smoke=False, *, workers=WORKERS,recover_from=None):
    if (selection.get('campaign'),selection.get('version'))!=(CAMPAIGN,SOURCE_VERSION):raise ValueError('Wrong full-suite selection')
    if workers not in range(1,WORKERS+1):raise ValueError('Use one to four workers')
    rows=selection['instances']
    if smoke:rows=[r for r in rows if (r['domain'],r['instance']) in [('acrobatics','p1'),('miner','p1'),('zenotravel','p1')]]
    cached={} if smoke else cached_references(rows)
    recovered,extra_cached,recovery_inputs=recovery(recover_from,rows) if recover_from else ([],{}, {})
    cached.update(extra_cached)
    reused={(r['domain'],r['instance']) for r in recovered}
    jobs=[]
    for row in rows:
        source=ROOT/SOURCE_DATASET/row['domain']/'metadata'/f'{row["instance"]}.json'
        for stage in ('construction','reference'):
            if stage=='construction' and (row['domain'],row['instance']) in reused:continue
            if stage=='reference' and (row['domain'],row['instance']) in cached:continue
            folder=directory/row['domain']/row['instance']/stage
            command=([sys.executable,'-m','planner.osfond.suite_worker',str(source),'--output',str(folder/'payload')]
                if stage=='construction' else [sys.executable,'-m','planner.reference_worker',
                    str(ROOT/row['reference_domain_path']),str(ROOT/row['reference_problem_path']),
                    '--mode','deterministic','--cooperative-seconds',str(25 if smoke else COOPERATIVE_SECONDS),
                    '--heuristic',REFERENCE_HEURISTIC,
                    '--output',str(folder/'reference.json')])
            jobs.append(dict(domain=row['domain'],instance=row['instance'],stage=stage,folder=str(folder),command=command))
    return dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,profile='smoke' if smoke else 'full-suite-build',
        workers=workers,memory_kb=MEMORY_KB,timeout_seconds=30 if smoke else WHOLE_SECONDS,
        cooperative_reference_seconds=25 if smoke else COOPERATIVE_SECONDS,
        construction_version='fond-katz-construction-v1',primary_seed=0,multipliers=list(MULTIPLIERS),
        absolute_controls=list(ABSOLUTE_CONTROLS),budget_rounding='floor; retain zero; deduplicate exact values',
        source_sha256=sources(),instances=rows,jobs=jobs,
        cached_references=[dict(domain=k[0],instance=k[1],**v) for k,v in sorted(cached.items())],
        recovered_constructions=recovered,recovery_input_sha256=recovery_inputs,
        recover_from=str(Path(recover_from).resolve()) if recover_from else None,
        reference_heuristic='native-unit-'+REFERENCE_HEURISTIC,
        reference_scope='Only all-outcome optimal classical hard-goal references; no robust-policy or OS planner comparison.',
        duplicate_policy='Keep all numbered tasks, marking structural duplicates; exclude motivating example.',
        pythonhashseed='0')


def collect(item):
    folder=Path(item['folder']);execution=json.loads((folder/'execution.json').read_text())
    if item['stage']=='construction':
        artifact=folder/'payload'/'construction.json'
        result=json.loads(artifact.read_text()) if artifact.exists() else {}
        status=result.get('state','time-limit' if execution['returncode'] in (124,137) else 'execution-error')
        if status!='constructed':raise ValueError(f'Construction failed for {item["domain"]}/{item["instance"]}: {status}, {result.get("error")}')
        if execution['returncode']!=0 or not result.get('stop_policy_replayed'):raise ValueError('Construction/replay execution failed')
        for key in ('domain','problem'):
            if digest(folder/'payload'/f'{key}.pddl')!=result['files'][key]:raise ValueError('Generated template hash mismatch')
        return dict(item,status='constructed',execution=execution,construction=result)
    artifact=folder/'reference.json';raw=json.loads(artifact.read_text()) if artifact.exists() else {}
    if execution['returncode'] not in (0,124,137,-9):raise ValueError('Reference execution failed')
    if raw.get('error') not in (None,'memory-error'):raise ValueError('Reference worker error: '+raw['error'])
    if raw.get('reference') is not None and not raw.get('replayed'):raise ValueError('Unreplayed reference incumbent')
    optimal=raw.get('optimal',False)
    if optimal and not (raw.get('complete') and raw.get('reference') is not None and raw.get('replayed')):
        raise ValueError('Invalid reference optimality certificate')
    status=('optimal' if optimal else 'classically-unsolvable' if raw.get('complete') else
        'unresolved-external-kill' if execution['returncode']==-9 else
        'memory-limit' if raw.get('error')=='memory-error' else 'unresolved-at-limit')
    reference=dict(status=status,cost=raw['reference']['cost'] if optimal else None,optimal=optimal,
        replayed=raw.get('replayed',False),origin='new-reference-search',
        certificate_heuristic=raw.get('heuristic'),
        incumbent_cost=raw['reference']['cost'] if raw.get('reference') is not None else None,
        artifact=str(artifact.relative_to(ROOT)) if artifact.exists() else None,
        artifact_sha256=digest(artifact) if artifact.exists() else None,
        execution=execution,counters=raw.get('counters'),grounding_seconds=raw.get('grounding_seconds'),search_seconds=raw.get('search_seconds'))
    return dict(item,status=status,reference=reference)


def recovery(folder,rows):
    """Import verified artifacts from a stopped run without rewriting its history."""
    folder=Path(folder).resolve()
    if ROOT/'runs' not in folder.parents:raise ValueError('Recover only a repository run')
    if json.loads((folder/'status.json').read_text())['state']=='running':raise ValueError('Cannot recover a running build')
    old=json.loads((folder/'manifest.json').read_text())
    if old.get('campaign')!=CAMPAIGN or old.get('version') not in ('1',VERSION):raise ValueError('Wrong recovery campaign')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    if old['native']!=native_provenance() or old['translator']!=translator_provenance():raise ValueError('Recovery backend differs')
    if any(importlib.metadata.version(p)!=v for p,v in old['packages'].items()):raise ValueError('Recovery packages differ')
    for path,h in old['source_sha256'].items():
        if path.startswith('planner/') or path in ('analysis/reference_replay.py','analysis/osfond_construction_audit.py'):
            if path=='planner/reference_worker.py' and h==LEGACY_REFERENCE_WORKER_SHA256:continue
            if digest(ROOT/path)!=h:raise ValueError('Recovery planning/compilation source differs: '+path)
    guards=dict(old['input_sha256'])
    for name in ('manifest.json','status.json'):guards[str((folder/name).relative_to(ROOT))]=digest(folder/name)
    if any(digest(ROOT/p)!=h for p,h in guards.items()):raise ValueError('Recovery frozen input/provenance changed')
    wanted={(r['domain'],r['instance']):r for r in rows}
    constructed=[];cached={}
    for item in old['jobs']:
        key=item['domain'],item['instance']
        if key not in wanted:continue
        job=Path(item['folder'])
        if not (job/'execution.json').exists():continue
        if item['stage']=='construction':
            result=collect(item);constructed.append(result)
            for name in ('execution.json','payload/construction.json','payload/domain.pddl','payload/problem.pddl'):
                path=job/name;guards[str(path.relative_to(ROOT))]=digest(path)
        else:
            path=job/'reference.json'
            if not path.exists():continue
            raw=json.loads(path.read_text())
            if not (raw.get('optimal') and raw.get('complete') and raw.get('replayed')):continue
            source=wanted[key]
            if any(raw.get(k+'_sha256')!=source['reference_'+k+'_sha256'] for k in ('domain','problem')):
                raise ValueError('Recovery reference input differs')
            ref=collect(item)['reference']
            if ref['status']!='optimal':raise ValueError('Recovery reference lacks certificate')
            cached[key]=dict(ref,origin='certified-recovery-reuse',report_path=str((folder/'manifest.json').relative_to(ROOT)),
                report_sha256=digest(folder/'manifest.json'),certificate_worker_sha256=old['source_sha256']['planner/reference_worker.py'])
            guards[str(path.relative_to(ROOT))]=digest(path)
            guards[str((job/'execution.json').relative_to(ROOT))]=digest(job/'execution.json')
    return constructed,cached,guards


def freeze_generated(data,records,references,directory,target):
    """Publish a new immutable collection only after all template audits succeed."""
    target=Path(target)
    if target.exists():raise ValueError('Refusing to overwrite an existing suite')
    staged=directory/'freeze-staging'
    if staged.exists():raise ValueError('Staging already exists')
    staged.mkdir()
    construction={(r['domain'],r['instance']):r for r in records if r['stage']=='construction'}
    if len(construction)!=len(data['instances']):raise ValueError('Missing constructed tasks')
    refs_path=directory/'references.json';atomic_json(refs_path,dict(schema_version=1,references=[dict(v,domain=k[0],instance=k[1]) for k,v in sorted(references.items())]))
    rows=[]
    for source in data['instances']:
        key=source['domain'],source['instance'];built=construction[key];details=built['construction'];ref=references[key]
        if ref['status']=='optimal' and not (ref['optimal'] and ref['replayed']):raise ValueError('Uncertified optimal reference')
        kind=('optimal-classical' if ref['cost'] is not None and ref['cost']>0 else 'zero-control' if ref['cost']==0 else
            'classically-unsolvable-control' if ref['status']=='classically-unsolvable' else 'unresolved-control')
        anchor=dict(kind=kind,cost=ref['cost'],status=ref['status'],report_path=str(refs_path.relative_to(ROOT)),report_sha256=digest(refs_path),certificate=ref)
        # Preserve the actual replayed plan with the frozen suite, not only an
        # ignored run path and an optimality flag.
        if ref.get('artifact'):
            artifact=ROOT/ref['artifact']
            if digest(artifact)!=ref['artifact_sha256']:raise ValueError('Reference artifact changed before freeze')
            relative=Path(key[0])/'references'/f'{key[1]}.json'
            dest=staged/relative;dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(artifact.read_bytes())
            anchor.update(record_path=str((target/relative).relative_to(ROOT)),record_sha256=ref['artifact_sha256'])
        row=dict(domain=key[0],instance=key[1],seed=0,profile='primary',source_selection_role='full-collection',
            source_metadata_path=str((ROOT/SOURCE_DATASET/key[0]/'metadata'/f'{key[1]}.json').relative_to(ROOT)),
            original_domain_sha256=source['domain_sha256'],original_problem_sha256=source['problem_sha256'],
            structural_duplicate_of=source['structural_duplicate_of'],reference=anchor,budgets=budgets(anchor),
            **{k:details[k] for k in ('utilities','assignment','initial_utility','maximum_utility','transition_audit','stop_policy_replayed')})
        for label in ('domain','problem'):
            content=(Path(built['folder'])/'payload'/f'{label}.pddl').read_bytes();h=hashlib.sha256(content).hexdigest()
            if h!=details['files'][label]:raise ValueError('Constructed payload changed')
            relative=Path(key[0])/(f'domain-{h[:16]}.pddl' if label=='domain' else f'instances/{key[1]}-seed0.pddl')
            path=staged/relative;path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists() and path.read_bytes()!=content:raise ValueError('Shared domain conflict')
            path.write_bytes(content);row[label+'_path']=str((target/relative).relative_to(ROOT));row[label+'_sha256']=h
        metadata=staged/key[0]/'metadata'/f'{key[1]}-seed0.json'
        metadata.parent.mkdir(parents=True,exist_ok=True)
        atomic_json(metadata,row);rows.append(row)
    manifest=dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,dataset_version='osfond-full-suite-v1',
        construction_version=data['construction_version'],source_collection=SOURCE_DATASET,
        source_selection_sha256=digest(ROOT/SOURCE_DATASET/'selection.json'),source_run=str(directory.relative_to(ROOT)),
        run_manifest_sha256=digest(directory/'manifest.json'),primary_seed=0,multipliers=list(MULTIPLIERS),
        absolute_controls=list(ABSOLUTE_CONTROLS),budget_rounding=data['budget_rounding'],
        selection='All 248 numbered sources; duplicates retained/marked; smoke is an explicit three-task subset.',
        source_revision=data['source_revision'],source_sha256=data['source_sha256'],native=data['native'],translator=data['translator'],packages=data['packages'],
        instances=rows)
    atomic_json(staged/'selection.json',manifest)
    (staged/'README.md').write_text('# Full OS/FOND primary suite v1\n\n'
        'Frozen uniform construction of all numbered original tasks. See selection.json and per-task metadata for provenance, utilities, references and budgets.\n\n'
        'One domain per identical content hash; problems in instances/, construction records in metadata/.\n'
        'Original goal literals have utility 10; floor(5% of eligible positive non-goal dynamic facts) have seeded utility 1–5. Seed 0 only.\n'
        'Positive certified optimal classical references use 25/50/100/200%, floored and deduplicated. Zero/unresolved/unsolvable reference exceptions use absolute 0/1/2/4 controls, separately labeled.\n'
        'Budget is query metadata; problem templates contain no :bound. Missing reference optima are never replaced with satisficing costs.\n'
        'Generation includes independent grounded transition/unit-cost comparison and initial stopping-policy replay. This collection does not contain planner-comparison results.\n')
    inventory={str(p.relative_to(staged)):digest(p) for p in sorted(staged.rglob('*')) if p.is_file()}
    atomic_json(staged/'files.json',inventory)
    target.parent.mkdir(parents=True,exist_ok=True);staged.rename(target)
    validate_suite(target)
    return manifest


def validate_suite(target):
    target=Path(target);manifest=json.loads((target/'selection.json').read_text())
    inventory=json.loads((target/'files.json').read_text())
    if any(digest(target/p)!=h for p,h in inventory.items()):raise ValueError('Suite inventory hash mismatch')
    for row in manifest['instances']:
        for key in ('domain','problem'):
            if digest(ROOT/row[key+'_path'])!=row[key+'_sha256']:raise ValueError('Suite input hash mismatch')
        if row['budgets']!=budgets(row['reference']):raise ValueError('Budget rule mismatch')
        if row['reference']['kind']=='optimal-classical' and not (row['reference']['cost']>0 and row['reference']['certificate']['optimal']):raise ValueError('Invalid normalization')
        anchor=row['reference']
        if anchor.get('record_path'):
            path=ROOT/anchor['record_path']
            if digest(path)!=anchor['record_sha256']:raise ValueError('Frozen reference record changed')
            record=json.loads(path.read_text())
            if anchor['cost'] is not None and not (record.get('optimal') and record.get('complete') and record.get('replayed')
                    and record['reference']['cost']==anchor['cost'] and len(record['reference']['plan'])==anchor['cost']):
                raise ValueError('Frozen reference plan/cost/certificate mismatch')
        elif anchor['cost'] is not None:raise ValueError('Certified reference plan missing')
        if row['assignment']['sampled_count']!=row['assignment']['eligible_count']//20:raise ValueError('Utility sampling rule mismatch')
        if not row['stop_policy_replayed']:raise ValueError('Missing stop replay')
    return dict(tasks=len(manifest['instances']),domains=len({r['domain'] for r in manifest['instances']}),
        reference_kinds={k:sum(r['reference']['kind']==k for r in manifest['instances']) for k in sorted({r['reference']['kind'] for r in manifest['instances']})},
        normalized_queries=sum(len(r['budgets']) for r in manifest['instances'] if r['reference']['kind']=='optimal-classical'),
        control_queries=sum(len(r['budgets']) for r in manifest['instances'] if r['reference']['kind']!='optimal-classical'),
        duplicates_retained=sum(r['structural_duplicate_of'] is not None for r in manifest['instances']),
        assignments_without_incidental_rewards=sum(r['assignment']['sampled_count']==0 for r in manifest['instances']))


def run(selection,smoke=False, *, workers=WORKERS,recover_from=None):
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    from planner.backends.downward import native_provenance
    from planner.backends.grounding import translator_provenance
    directory=ROOT/'runs'/CAMPAIGN/(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+('smoke-' if smoke else '')+uuid.uuid4().hex[:8]);directory.mkdir(parents=True)
    data=manifest(selection,directory,smoke,workers=workers,recover_from=recover_from)
    data.update(source_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        native=native_provenance(),translator=translator_provenance(),packages={p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')})
    files={str((ROOT/SOURCE_DATASET/'selection.json').relative_to(ROOT)):digest(ROOT/SOURCE_DATASET/'selection.json')}
    files.update(data['recovery_input_sha256'])
    for cached in data['cached_references']:
        for key in ('artifact','report_path'):
            path=cached[key];expected=cached['artifact_sha256' if key=='artifact' else 'report_sha256']
            if digest(ROOT/path)!=expected:raise ValueError('Cached reference provenance changed')
            files[path]=expected
    for row in data['instances']:
        for key in ('domain','problem','reference_domain','reference_problem'):
            path=row[key+'_path'];h=digest(ROOT/path)
            if h!=row[key+'_sha256']:raise ValueError('Frozen source differs')
            files[path]=h
        path=str(Path(SOURCE_DATASET)/row['domain']/'metadata'/f'{row["instance"]}.json');files[path]=digest(ROOT/path)
    data['input_sha256']=files;atomic_json(directory/'manifest.json',data)
    atomic_json(directory/'status.json',dict(state='running',controller_pid=os.getpid()))
    print('Run:',directory,flush=True)
    lock=threading.Lock();active=set();cancelled=threading.Event()
    records=list(data['recovered_constructions']);reused_count=len(records);started=time.monotonic()
    atomic_json(directory/'progress.json',dict(finished=0,total=len(data['jobs']),reused_constructions=reused_count,stage='starting',records=records))
    environment=dict(os.environ);environment['PYTHONPATH']=str(ROOT)+os.pathsep+environment.get('PYTHONPATH','')
    def job(item):
        folder=Path(item['folder']);folder.mkdir(parents=True)
        atomic_json(folder/'request.json',dict(folder=str(folder),command=item['command'],timeout_seconds=data['timeout_seconds'],memory_kb=MEMORY_KB))
        with (folder/'worker.log').open('w') as stream:
            with lock:
                if cancelled.is_set():return None
                p=subprocess.Popen([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'execution.json')],
                    cwd=ROOT,env=environment,start_new_session=True,stdout=stream,stderr=stream);active.add(p.pid)
            try:p.wait()
            finally:
                stop_session(p.pid)
                with lock:active.discard(p.pid)
        if p.returncode!=0 or not (folder/'execution.json').exists():raise RuntimeError('Full suite infrastructure failure')
        return collect(item)
    pool=ThreadPoolExecutor(max_workers=workers);futures=[]
    try:
        # Construct/audit every task first, then spend time on reference proofs.
        for stage in ('construction','reference'):
            futures=[pool.submit(job,j) for j in data['jobs'] if j['stage']==stage]
            for future in as_completed(futures):
                row=future.result();records.append(row)
                atomic_json(directory/'progress.json',dict(finished=len(records)-reused_count,total=len(data['jobs']),reused_constructions=reused_count,stage=stage,records=records))
                print(f'{len(records)-reused_count}/{len(data["jobs"])} {row["domain"]}/{row["instance"]} {stage}: {row["status"]}',flush=True)
                if smoke and time.monotonic()-started>60:raise TimeoutError('Suite-build smoke exceeded 60 seconds')
        if sources()!=data['source_sha256'] or any(digest(ROOT/p)!=h for p,h in files.items()):raise ValueError('Source/input changed during suite build')
        translator_provenance.cache_clear()
        if native_provenance()!=data['native'] or translator_provenance()!=data['translator']:raise ValueError('Backend changed during suite build')
        if {p:importlib.metadata.version(p) for p in data['packages']}!=data['packages']:raise ValueError('Package versions changed')
        references={(r['domain'],r['instance']):r for r in data['cached_references']}
        for row in records:
            if row['stage']=='reference':references[row['domain'],row['instance']]=row['reference']
        if len(references)!=len(data['instances']):raise ValueError('Missing reference status')
        if smoke:
            expected={('acrobatics','p1'):2,('miner','p1'):5,('zenotravel','p1'):0}
            if any(ref['status']!='optimal' or ref['cost']!=expected[key] for key,ref in references.items()):raise ValueError('Smoke reference costs changed')
        target=directory/'frozen-suite' if smoke else ROOT/TARGET_DATASET
        frozen=freeze_generated(data,records,references,directory,target);summary=validate_suite(target)
        report=dict(campaign=CAMPAIGN,version=VERSION,summary=summary,records=records,
            reused_optima=len(data['cached_references']),reused_constructions=reused_count,
            target=str(target.relative_to(ROOT)),wall_seconds=time.monotonic()-started)
        atomic_json(directory/'report.json',report);atomic_json(directory/'status.json',dict(state='finished'))
        print('Frozen suite:',target,flush=True);print(json.dumps(summary,indent=2),flush=True)
        return directory,report
    except BaseException as error:
        with lock:cancelled.set();pids=list(active)
        for pid in pids:stop_session(pid)
        for future in futures:future.cancel()
        atomic_json(directory/'status.json',dict(state='interrupted',error=f'{type(error).__name__}: {error}'))
        raise
    finally:pool.shutdown(wait=True,cancel_futures=True)
