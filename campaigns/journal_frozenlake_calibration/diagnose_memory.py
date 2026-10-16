"""Opt-in diagnostic repeat of four previously memory-limited two-stage jobs."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime,timezone

from .run import ROOT, job, expected
from experiment_support.benchmark_generators.frozenlake_family import generate
from experiment_support.campaigns import digest
from experiment_support.execution import atomic_json


def main():
    if os.environ.get('PYTHONHASHSEED') != '0' or os.environ.get('BOAND_PROGRESS') != '1':
        raise ValueError('Set PYTHONHASHSEED=0 BOAND_PROGRESS=1')
    directory=ROOT/'runs/frozenlake_memory'/datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    directory.mkdir(parents=True)
    entries=[]
    for height in (4,5):
        folder=directory/'inputs'/f'h{height}'
        metadata=generate(folder,'open-rooms',width=5,height=height,stages=2)
        record=metadata['instances'][0]
        entries.append({'case':('open-rooms',height,2),'geometry':record,
                        'domain_path':str(folder/'domain.pddl'),
                        'problem_path':str(folder/(record['instance']+'.pddl')),
                        'expected_front':expected(('open-rooms',height,2)),
                        'domain_sha256':digest(folder/'domain.pddl'),'problem_sha256':record['pddl_sha256']})
    sources=[*ROOT.joinpath('planner').glob('*.py'),Path(__file__),Path(__file__).with_name('run.py')]
    hashes={str(p.relative_to(ROOT)):digest(p) for p in sources}
    atomic_json(directory/'manifest.json',{'definition':'memory-diagnostic-1','workers':2,
               'timeout_seconds':600,'memory_kb':6000000,'seed':0,'progress':'enabled',
               'repetitions':1,'entries':entries,'source_sha256':hashes,
               'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()})
    for p in sources:
        target=directory/'source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    print(directory,flush=True)
    atomic_json(directory/'status.json',{'state':'running'})
    try:
        jobs=[(c,e) for e in entries for c in ('hmax','lmcut')]
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows=list(pool.map(lambda pair:job(directory,pair[0],pair[1]),jobs))
        if any(digest(ROOT/p)!=sha for p,sha in hashes.items()):raise ValueError('Source changed')
        for entry in entries:
            for field in ('domain','problem'):
                if digest(Path(entry[field+'_path']))!=entry[field+'_sha256']:raise ValueError('Input changed')
        atomic_json(directory/'measurements.json',rows)
        atomic_json(directory/'status.json',{'state':'finished','jobs':len(rows)})
    except Exception as error:
        atomic_json(directory/'status.json',{'state':'failed','error':str(error)})
        raise


if __name__=='__main__':main()
