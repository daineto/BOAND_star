"""Repeated bounded PRP probes of the certified width-5 room family.

PYTHONHASHSEED=0 .venv/bin/python -m analysis.prp_width5_probe
Runs sequentially, at 6,000,000 KB and 30 seconds per invocation; seed zero.
No frozen campaign or benchmark is changed. Independent replay is untimed.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER,provenance
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration
from experiment_support.benchmark_generators.frozenlake_rooms import grid
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render
from experiment_support.campaigns import digest
from experiment_support.execution import atomic_json

ROOT=Path(__file__).resolve().parents[1]


def run():
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    directory=ROOT/'runs/journal_prp_width5'/datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    directory.mkdir(parents=True)
    flags=(*ExternalConfiguration().flags[:-1],'30')
    sources=['analysis/prp_width5_probe.py','experiment_support/external_job.py','analysis/prp_replay.py',
             'experiment_support/benchmark_generators/frozenlake_rooms.py','experiment_support/benchmark_generators/frozenlake.py']
    manifest={'definition':1,'width':5,'heights':list(range(4,11)),'entry_row':2,'exit_row':1,'stages':1,
              'repetitions':3,'workers':1,'memory_kb':6000000,'timeout_seconds':30,'seed':0,'flags':flags,
              'planner_provenance':provenance(DEFAULT_PLANNER),'source_sha256':{s:digest(ROOT/s) for s in sources},
              'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'inputs':{}}
    for s in sources:
        target=directory/'source'/s;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/s).read_bytes())
    inputs=directory/'inputs';inputs.mkdir();(inputs/'domain.pddl').write_bytes(DOMAIN.read_bytes())
    for height in manifest['heights']:
        record=grid(5,height,1);problem=inputs/f'h{height}.pddl';problem.write_text(render(record))
        manifest['inputs'][str(height)]={'problem_sha256':digest(problem),'geometry':record}
    manifest['domain_sha256']=digest(inputs/'domain.pddl');atomic_json(directory/'manifest.json',manifest)
    print(directory,flush=True);rows=[]
    for repetition in range(3):
        for height in (manifest['heights'] if repetition%2==0 else reversed(manifest['heights'])):
            folder=directory/str(repetition)/f'h{height}';folder.mkdir(parents=True)
            problem=inputs/f'h{height}.pddl'
            request={'folder':str(folder),'command':[str(DEFAULT_PLANNER),str(inputs/'domain.pddl'),str(problem),*flags],
                     'memory_kb':6000000,'timeout_seconds':30}
            atomic_json(folder/'request.json',request)
            subprocess.run([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'execution.json')],check=True)
            execution=json.loads((folder/'execution.json').read_text())
            replay={'folder':str(folder),'domain_path':str(inputs/'domain.pddl'),'problem_path':str(problem),'memory_kb':6000000}
            if (folder/'policy.out').exists():
                atomic_json(folder/'replay-request.json',replay)
                with (folder/'replay.log').open('w') as log:
                    code=subprocess.run(['timeout','--kill-after=5','30',sys.executable,'-m','analysis.prp_replay',str(folder/'replay-request.json'),str(folder/'validation.json')],stdout=log,stderr=log).returncode
                validation=json.loads((folder/'validation.json').read_text()) if (folder/'validation.json').exists() else {'status':'replay_failed','returncode':code}
            else:validation={'status':'no_policy'}
            row={'height':height,'repetition':repetition,'execution':execution,'validation':validation}
            rows.append(row);atomic_json(directory/'measurements.json',rows)
            print(height,repetition,execution['wall_seconds'],validation,flush=True)
    if provenance(DEFAULT_PLANNER)!=manifest['planner_provenance']:raise ValueError('PRP changed during execution')
    if any(digest(ROOT/s)!=h for s,h in manifest['source_sha256'].items()):raise ValueError('Source changed during execution')
    if digest(inputs/'domain.pddl')!=manifest['domain_sha256']:raise ValueError('Domain changed')
    for height,entry in manifest['inputs'].items():
        if digest(inputs/f'h{height}.pddl')!=entry['problem_sha256']:raise ValueError('Input changed')
    summary=[]
    for height in manifest['heights']:
        selected=[r for r in rows if r['height']==height];valid=all(r['validation']['status']=='valid' for r in selected)
        def timings(field):
            values=[r['execution'][field] for r in selected]
            return {'median':statistics.median(values),'min':min(values),'max':max(values)} if all(v is not None for v in values) else None
        summary.append({'height':height,'proper_exports':sum(r['validation']['status']=='valid' for r in selected),
                        'whole_invocation':timings('wall_seconds'),
                        'certification_wall':timings('first_strong_cyclic_certification_wall_seconds') if valid else None,
                        'certification_search':timings('first_strong_cyclic_certification_search_seconds') if valid else None,
                        'construction_search':timings('first_policy_search_seconds') if valid else None,
                        'costs':sorted({(r['validation']['best'],r['validation']['worst']) for r in selected if r['validation']['status']=='valid'}),
                        'reachable_states':sorted({r['validation']['reachable_states'] for r in selected if r['validation']['status']=='valid'}),
                        'peak_child_rss_kb':max(r['execution']['peak_child_rss_kb'] for r in selected)})
    atomic_json(directory/'summary.json',summary);atomic_json(directory/'status.json',{'state':'finished','jobs':len(rows)})
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':run()
