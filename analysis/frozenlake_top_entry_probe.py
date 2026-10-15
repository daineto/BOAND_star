"""Bounded width-5 room checks with entry row h-1 and exit row 1.

Run with PYTHONHASHSEED=0 .venv/bin/python -m analysis.frozenlake_top_entry_probe.
Independent exact fronts plus three sequential PRP repetitions per height.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
from analysis.finite_policy_oracle import front
from analysis.serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,label
from experiment_support.benchmark_generators.frozenlake_stages import grid_actions
from experiment_support.campaigns import digest
from experiment_support.execution import atomic_json
from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER,provenance
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration

ROOT=Path(__file__).resolve().parents[1]


def room(height):
    if isinstance(height,bool) or not isinstance(height,int) or height<3:raise ValueError('Height must be an integer >= 3')
    ox,oy=4,1
    ice={(ox+x,oy+y) for x in range(5) for y in range(height) if (x,y)!=(4,0)}
    start=(11,height);goal=(1,2)
    ice.update((x,height) for x in range(9,12));ice.update((x,2) for x in range(1,4))
    return {'instance':f'top-entry-w5-h{height}','width':13,'height':height+2,'start':list(start),'goal':list(goal),
            'room_origins':[[ox,oy]],'room_widths':[5],'room_heights':[height],'entry_row':height-1,'exit_row':1,
            'cells':[[x,y,'ice' if (x,y) in ice else 'wall'] for x in range(13) for y in range(height+2)]}


def encode(value):
    if isinstance(value,float) and value==float('inf'):return 'infinity'
    if isinstance(value,dict):return {str(k):encode(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [encode(v) for v in value]
    return value


def run():
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    resource.setrlimit(resource.RLIMIT_AS,(6000000*1024,)*2)
    directory=ROOT/'runs/frozenlake_top_entry'/datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ');directory.mkdir(parents=True)
    flags=(*ExternalConfiguration().flags[:-1],'30');heights=list(range(3,13))
    sources=['analysis/frozenlake_top_entry_probe.py','analysis/finite_policy_oracle.py','analysis/serial_tradeoff_oracle.py',
             'analysis/reachable_policy_oracle.py','analysis/frozenlake_tradeoffs.py','analysis/prp_replay.py',
             'experiment_support/external_job.py','experiment_support/benchmark_generators/frozenlake.py',
             'experiment_support/benchmark_generators/frozenlake_stages.py']
    manifest={'definition':1,'heights':heights,'width':5,'entry_row':'h-1','exit_row':1,'ports':3,'workers':1,
              'memory_kb':6000000,'timeout_seconds':30,'oracle_seconds':20,'oracle_nodes':1000000,'seed':0,'repetitions':3,
              'flags':flags,'planner_provenance':provenance(DEFAULT_PLANNER),'source_sha256':{s:digest(ROOT/s) for s in sources},
              'domain_sha256':digest(DOMAIN),'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'input_sha256':{}}
    for s in sources:
        dest=directory/'source'/s;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/s).read_bytes())
    inputs=directory/'inputs';inputs.mkdir();(inputs/'domain.pddl').write_bytes(DOMAIN.read_bytes())
    print(directory,flush=True);certificates=[]
    for h in heights:
        r=room(h);problem=inputs/f'h{h}.pddl';problem.write_text(render(r));manifest['input_sha256'][str(h)]=digest(problem)
        atomic_json(inputs/f'h{h}.json',r)
    atomic_json(directory/'manifest.json',manifest)
    for h in heights:
        r=room(h);actions=original_actions(inputs/'domain.pddl',inputs/f'h{h}.pddl')
        assert {label(s):sorted(tuple(sorted(label(t) for t in outs)) for outs in opts) for s,opts in grid_actions(r).items()}=={s:sorted(tuple(a['outcomes']) for a in opts) for s,opts in actions.items()}
        try:
            result=front({s:[tuple(a['outcomes']) for a in opts] for s,opts in actions.items()},label(r['start']),label(r['goal']),seconds=20)
            certificate={'height':h,'status':'complete','result':encode(result)}
        except RuntimeError as error:certificate={'height':h,'status':'limit','error':str(error)}
        certificates.append(certificate);atomic_json(directory/'certificates.json',certificates)
        print('oracle',h,certificate['status'],certificate.get('result',{}).get('front'),flush=True)
    measurements=[]
    for repetition in range(3):
        for h in (heights if repetition%2==0 else reversed(heights)):
            folder=directory/str(repetition)/f'h{h}';folder.mkdir(parents=True)
            request={'folder':str(folder),'command':[str(DEFAULT_PLANNER),str(inputs/'domain.pddl'),str(inputs/f'h{h}.pddl'),*flags],'memory_kb':6000000,'timeout_seconds':30}
            atomic_json(folder/'request.json',request)
            subprocess.run([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'execution.json')],check=True)
            execution=json.loads((folder/'execution.json').read_text())
            if (folder/'policy.out').exists():
                request={'folder':str(folder),'domain_path':str(inputs/'domain.pddl'),'problem_path':str(inputs/f'h{h}.pddl'),'memory_kb':6000000}
                atomic_json(folder/'replay-request.json',request)
                with (folder/'replay.log').open('w') as log:
                    code=subprocess.run(['timeout','--kill-after=5','30',sys.executable,'-m','analysis.prp_replay',str(folder/'replay-request.json'),str(folder/'validation.json')],stdout=log,stderr=log).returncode
                validation=json.loads((folder/'validation.json').read_text()) if (folder/'validation.json').exists() else {'status':'replay_failed','returncode':code}
            else:validation={'status':'no_policy'}
            measurements.append({'height':h,'repetition':repetition,'execution':execution,'validation':validation})
            atomic_json(directory/'measurements.json',measurements);print('PRP',h,repetition,validation,flush=True)
    if provenance(DEFAULT_PLANNER)!=manifest['planner_provenance']:raise ValueError('PRP changed')
    if any(digest(ROOT/s)!=v for s,v in manifest['source_sha256'].items()):raise ValueError('Source changed')
    if digest(inputs/'domain.pddl')!=manifest['domain_sha256']:raise ValueError('Domain changed')
    for h,v in manifest['input_sha256'].items():
        if digest(inputs/f'h{h}.pddl')!=v:raise ValueError('Input changed')
    summary=[]
    for certificate in certificates:
        h=certificate['height'];rows=[r for r in measurements if r['height']==h]
        valid=all(r['validation']['status']=='valid' for r in rows)
        def timing(field):
            values=[r['execution'][field] for r in rows]
            return {'median':statistics.median(values),'min':min(values),'max':max(values)} if all(v is not None for v in values) else None
        summary.append({'height':h,'oracle':{k:v for k,v in certificate.items() if k!='result'},'front':certificate.get('result',{}).get('front'),
                        'prp_proper_exports':sum(r['validation']['status']=='valid' for r in rows),
                        'prp_costs':sorted({(r['validation']['best'],r['validation']['worst']) for r in rows if r['validation']['status']=='valid'}),
                        'prp_search':timing('first_strong_cyclic_certification_search_seconds') if valid else None,
                        'prp_invocation':timing('wall_seconds'),'reachable_states':sorted({r['validation']['reachable_states'] for r in rows if r['validation']['status']=='valid'})})
    atomic_json(directory/'summary.json',summary);atomic_json(directory/'status.json',{'state':'finished','cases':len(heights),'prp_jobs':len(measurements)})
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':run()
