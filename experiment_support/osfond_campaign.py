"""Bounded OS/FOND JSON campaign execution with durable raw job artifacts."""
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeoutError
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

from .campaigns import digest, input_path, read_instances
from .execution import atomic_json, stop_session

ROOT = Path(__file__).resolve().parents[1]


def source_hashes(campaign):
    files = [p for p in (ROOT/'planner').rglob('*.py')
             if not set(p.relative_to(ROOT/'planner').parts) & {'pddl', 'pyperplan', 'fondutils'}]
    files += [ROOT/'analysis/osfond_replay.py', ROOT/'analysis/osfond_results.py',
              Path(__file__), ROOT/'experiment_support/external_job.py',
              ROOT/'experiment_support/execution.py', ROOT/'experiment_support/campaigns.py',
              ROOT/'experiment_support/models.py', campaign.instance_manifest]
    files += list(campaign.instance_manifest.parent.glob('*.py'))
    files += list(campaign.instance_manifest.parent.glob('*.json'))
    return {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(files))}


def manifest(campaign, directory, *, verify_native=False):
    campaign.validate()
    entries = read_instances(campaign, 'smoke')
    jobs = []
    for label in campaign.profiles['smoke'].configurations:
        configuration = campaign.configurations[label]
        for entry in entries:
            folder = directory/configuration.name/entry['domain']/entry['instance']
            command = [sys.executable, '-m', 'planner.osfond',
                       str(input_path(entry['domain_path'])), str(input_path(entry['problem_path'])),
                       *configuration.flags, '--output', str(folder/'answers.json')]
            jobs.append({'label': label, 'domain': entry['domain'], 'instance': entry['instance'],
                         'folder': str(folder), 'command': command})
    result = {'schema_version': 1, 'campaign': {'id': campaign.campaign_id, 'version': campaign.version},
              'profile': 'smoke', 'scope': 'analytical-validation-only', 'jobs': jobs,
              'instances': entries, 'workers': campaign.default_workers,
              'timeout_seconds': campaign.timeout_seconds, 'memory_kb': campaign.memory_kb,
              'pythonhashseed': '0', 'source_sha256': source_hashes(campaign),
              'packages': {p: importlib.metadata.version(p) for p in
                           ('pddl', 'pyperplan', 'unified-planning', 'networkx')}}
    if verify_native and any(c.grounder == 'downward-direct' for c in campaign.configurations.values()):
        from planner.backends.downward import native_provenance
        result['native_build'] = native_provenance()
        from planner.backends.grounding import translator_provenance
        result['translator'] = translator_provenance()
    return result


def run_smoke(campaign, expected, *, directory=None, suite_seconds=60):
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Set PYTHONHASHSEED=0')
    if expected.get('schema_version') != 1 or expected.get('campaign_version') != campaign.version:
        raise ValueError('Expected results use a different campaign definition')
    if expected.get('cost_fields') != ['c_min', 'c_max', 'u_min', 'u_max']:
        raise ValueError('Expected result fields use unsupported cost/utility semantics')
    if campaign.default_workers > 4 or campaign.memory_kb != 6_000_000:
        raise ValueError('This runner requires the approved four-worker/6,000,000 KB envelope')
    started = time.monotonic()
    if directory is None:
        stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
        directory = ROOT/'runs'/campaign.campaign_id/f'{stamp}-smoke-{uuid.uuid4().hex[:8]}'
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    data = manifest(campaign, directory, verify_native=True)
    identities = {f'{e["domain"]}/{e["instance"]}' for e in data['instances']}
    if set(expected.get('outcomes', {})) != identities:
        raise ValueError('Expected outcomes differ from the frozen smoke selection')
    data['source_revision'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True, timeout=5).strip()
    atomic_json(directory/'manifest.json', data)
    atomic_json(directory/'expected.json', expected)
    print(f'Manifest: {directory / "manifest.json"}', flush=True)
    active, lock, cancelled = set(), threading.Lock(), threading.Event()
    environment = dict(os.environ)
    environment['PYTHONPATH'] = str(ROOT) + os.pathsep + environment.get('PYTHONPATH', '')

    def job(item):
        folder = Path(item['folder'])
        folder.mkdir(parents=True)
        request = {'folder': str(folder), 'command': item['command'],
                   'memory_kb': campaign.memory_kb, 'timeout_seconds': campaign.timeout_seconds}
        atomic_json(folder/'request.json', request)
        with (folder/'worker.log').open('w') as log:
            with lock:
                if cancelled.is_set():
                    return
                process = subprocess.Popen([sys.executable, '-m', 'experiment_support.external_job',
                                             str(folder/'request.json'), str(folder/'execution.json')],
                                            cwd=ROOT, env=environment, start_new_session=True,
                                            stdout=log, stderr=log)
                active.add(process.pid)
            try:
                code = process.wait()
            finally:
                stop_session(process.pid)
                with lock:
                    active.discard(process.pid)
        if code != 0 or not (folder/'execution.json').is_file():
            raise ValueError(f'{item["label"]}/{item["instance"]}: worker failure')
        execution = json.loads((folder/'execution.json').read_text())
        if execution.get('state') != 'finished' or execution.get('returncode') != 0:
            raise ValueError(f'{item["label"]}/{item["instance"]}: unsuccessful execution {execution}')
        return item

    pool = ThreadPoolExecutor(max_workers=campaign.default_workers)
    futures = []
    try:
        futures = [pool.submit(job, item) for item in data['jobs']]
        remaining = max(0, suite_seconds - (time.monotonic()-started))
        for number, future in enumerate(as_completed(futures, timeout=remaining), 1):
            item = future.result()
            print(f'{number}/{len(futures)} {item["label"]}/{item["instance"]}', flush=True)
    except BaseException as error:
        with lock:
            cancelled.set()
            processes = list(active)
        for pid in processes:
            stop_session(pid)
        for future in futures:
            future.cancel()
        atomic_json(directory/'status.json', {'state': 'failed', 'phase': 'execution'})
        if isinstance(error, FuturesTimeoutError):
            raise TimeoutError('OS/FOND smoke exceeded its suite deadline during execution') from error
        raise
    finally:
        pool.shutdown(wait=True, cancel_futures=True)

    from analysis.osfond_results import check_record
    from planner.osfond.parsing import load_pddl_task
    atomic_json(directory/'status.json', {'state': 'validating'})
    entries = {(e['domain'], e['instance']): e for e in data['instances']}
    tasks, records, policies = {}, [], 0
    for item in data['jobs']:
        if time.monotonic() - started > suite_seconds:
            raise TimeoutError('OS/FOND smoke exceeded its suite deadline during validation')
        configuration = campaign.configurations[item['label']]
        entry = entries[item['domain'], item['instance']]
        key = item['domain'], item['instance'], configuration.grounder
        if key not in tasks:
            tasks[key] = load_pddl_task(input_path(entry['domain_path']), input_path(entry['problem_path']),
                                         backend=configuration.grounder)
        task, budget = tasks[key]
        folder = Path(item['folder'])
        record = json.loads((folder/'answers.json').read_text())
        if record['budget'] != str(budget):
            raise ValueError('Result budget differs from frozen input')
        expected_key = f'{item["domain"]}/{item["instance"]}'
        check = check_record(record, expected['outcomes'][expected_key][configuration.utilities],
                             task, configuration, entry)
        policies += check['policies']
        records.append({'label': item['label'], 'domain': item['domain'], 'instance': item['instance'], **check,
                        'timings': record['timings'], 'counters': record['counters']})
    if data['source_sha256'] != source_hashes(campaign):
        raise ValueError('Planner/execution/analysis source changed during the smoke suite')
    read_instances(campaign, 'smoke')
    if 'native_build' in data:
        from planner.backends.downward import native_provenance
        from planner.backends.grounding import translator_provenance
        translator_provenance.cache_clear()
        if data['native_build'] != native_provenance() or data['translator'] != translator_provenance():
            raise ValueError('Pinned backend dependency changed during execution')
    if time.monotonic() - started > suite_seconds:
        raise TimeoutError('OS/FOND smoke exceeded its suite deadline')
    report = {'completed_queries': len(records), 'validated_policies': policies,
              'wall_seconds': time.monotonic()-started, 'runs': records}
    atomic_json(directory/'smoke-validation.json', report)
    atomic_json(directory/'status.json', {'state': 'finished', 'validated': True})
    return directory, report
