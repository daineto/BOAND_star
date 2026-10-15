"""Controlled PRP/BOAND timing probe on the fixed journal performance selection.

Run with PYTHONHASHSEED=0 .venv/bin/python -m analysis.prp_performance_timing.
One active job, three repetitions, alternating planner order; replay is untimed.
PRP's certification message is an internal claim, not an independently replayed
snapshot. Only the final export is replayed. Missing messages remain missing.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from experiment_support.campaigns import read_instances, input_path, digest
from experiment_support.execution import atomic_json
from campaigns.journal_development.campaign import CAMPAIGN
from campaigns.journal_prp_comparison.run import provenance, DEFAULT_PLANNER
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration
from analysis.results import read_stats

ROOT=Path(__file__).resolve().parents[1]


def run():
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    directory=ROOT/'runs'/'prp_performance_timing'/datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    directory.mkdir(parents=True)
    entries=read_instances(CAMPAIGN,'performance')
    sources=['analysis/prp_performance_timing.py','experiment_support/external_job.py','planner/search.py','analysis/replay_job.py','analysis/prp_replay.py']
    hashes={p:digest(ROOT/p) for p in sources}
    manifest={'definition':1,'selection':'journal_development/performance','entries':entries,
              'repetitions':3,'workers':1,'timeout_seconds':30,'memory_kb':6000000,
              'seed':0,'boand_configuration':'BOAND direct hmax','prp_flags':(*ExternalConfiguration().flags[:-1], '30'),
              'planner_provenance':provenance(DEFAULT_PLANNER),'source_sha256':hashes,
              'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()}
    atomic_json(directory/'manifest.json',manifest)
    for p in sources:
        target=directory/'source'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/p).read_bytes())
    expected=json.loads((ROOT/'campaigns/journal_development/performance-expected.json').read_text())['costs']
    rows=[]
    env=dict(os.environ,BOAND_TIMING_EVENTS='1',PYTHONPATH=str(ROOT))
    print(directory,flush=True)
    for repeat in range(3):
        for entry in entries:
            key=entry['domain']+'/'+entry['instance']
            for planner in (('BOAND','PRP') if repeat%2==0 else ('PRP','BOAND')):
                folder=directory/str(repeat)/planner/key;folder.mkdir(parents=True)
                domain=str(input_path(entry['domain_path']));problem=str(input_path(entry['problem_path']))
                if planner=='PRP':
                    flags=list(ExternalConfiguration().flags);flags[-1]='30'
                    command=[str(DEFAULT_PLANNER),domain,problem,*flags]
                else:command=[sys.executable,str(ROOT/'planner/planner.py'),domain,problem,str(folder),*CAMPAIGN.configurations['BOAND direct hmax'].flags]
                request={'folder':str(folder),'command':command,'timeout_seconds':30,'memory_kb':6000000}
                atomic_json(folder/'request.json',request)
                subprocess.run([sys.executable,'-m','experiment_support.external_job',str(folder/'request.json'),str(folder/'execution.json')],env=env,check=True)
                execution=json.loads((folder/'execution.json').read_text())
                row={'repeat':repeat,'planner':planner,'instance':key,'execution':execution,'folder':str(folder)}
                replay={'domain_path':domain,'problem_path':problem,'folder':str(folder),'memory_kb':6000000}
                if planner=='BOAND':
                    stats_files=list(folder.glob('*.stats'));stats=read_stats(stats_files[0]) if stats_files else ()
                    solutions=[s for s in stats if s['best']!=-1]
                    costs=sorted([[s['best'],s['worst']] for s in solutions])
                    row.update(stats=stats,complete=bool(stats and stats[-1]['best']==-1),costs=costs)
                    if not row['complete'] or costs!=sorted(expected[key]):raise ValueError(f'BOAND regression {key}: {row}')
                    policies=sorted(folder.glob('*.boand.*.out'))
                    if len(policies)!=len(solutions):raise ValueError('Policy count mismatch')
                    replay['policies']=[[str(p),[s['best'],s['worst']]] for p,s in zip(policies,solutions)]
                    module='analysis.replay_job'
                else:module='analysis.prp_replay'
                if planner=='BOAND' or (folder/'policy.out').exists():
                    atomic_json(folder/'replay-request.json',replay)
                    with (folder/'replay.log').open('w') as log:
                        code=subprocess.run(['timeout','--kill-after=5','30',sys.executable,'-m',module,str(folder/'replay-request.json'),str(folder/'validation.json')],stdout=log,stderr=log,env=env).returncode
                    row['validation']=json.loads((folder/'validation.json').read_text()) if (folder/'validation.json').exists() else {'status':'replay_failed','returncode':code}
                    if planner=='BOAND' and row['validation']['status']!='valid':raise ValueError(row)
                else:row['validation']={'status':'no_policy'}
                rows.append(row);atomic_json(directory/'measurements.json',rows)
                print(repeat,planner,key,execution['wall_seconds'],row['validation']['status'],flush=True)
    if provenance(DEFAULT_PLANNER)!=manifest['planner_provenance']:raise ValueError('PRP changed')
    if any(digest(ROOT/p)!=h for p,h in hashes.items()):raise ValueError('Source changed')
    read_instances(CAMPAIGN,'performance')
    atomic_json(directory/'status.json',{'state':'finished','jobs':len(rows)})

if __name__=='__main__':run()
