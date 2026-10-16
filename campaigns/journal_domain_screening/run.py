"""Small fixed candidates, independent references, BOAND checks and PRP replay."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
import argparse
import os
from pathlib import Path
import resource
import subprocess
import sys

from analysis.pddl_small_oracle import solve
from experiment_support.benchmark_generators.domain_tradeoffs import generate
from experiment_support.benchmark_generators.frozenlake_corner_ports import encode
from experiment_support.campaigns import digest
from experiment_support.execution import atomic_json
from campaigns.journal_frozenlake_calibration.run import job,ROOT
from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER,provenance


def main():
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reuse-prior-run',type=Path)
    args=parser.parse_args()
    prior=args.reuse_prior_run.resolve() if args.reuse_prior_run else None
    directory=ROOT/'runs/journal_domain_screening'/datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')
    metadata=generate(directory/'inputs')
    # The sequential oracle is capped too; children inherit the same per-process cap.
    resource.setrlimit(resource.RLIMIT_AS,(6000000*1024,)*2)
    entries=[]
    (directory/'oracles').mkdir()
    print(directory,flush=True)
    for record in metadata['instances']:
        reference=None
        if not record['extra_blocks']:
            reference=solve(record['domain_path'],record['problem_path'],seconds=5,max_states=2000,max_nodes=100000)
            atomic_json(directory/'oracles'/f"{record['domain']}.json",encode(reference))
        entries.append({**record,'identity':record['domain']+'/'+record['instance'],
                        'case':(record['domain'],0,0),'expected_front':[[b,999999 if w==float('inf') else w] for b,w in reference['front']] if reference else [],
                        'check_expected_front':reference is not None,'timeout_seconds':30,'replay_module':'analysis.original_pddl_replay_job'})
    if prior:
        recorded=json.loads((prior/'manifest.json').read_text())
        if provenance(DEFAULT_PLANNER)!=recorded['prp_provenance']:raise ValueError('Changed PRP')
        for name,sha in recorded['source_sha256'].items():
            if name.startswith('planner/') and digest(ROOT/name)!=sha:raise ValueError('Changed planner')
        old={e['identity']:e for e in recorded['entries']}
        for e in entries:
            for field in ('domain_sha256','problem_sha256','expected_front','timeout_seconds'):
                if e[field]!=old[e['identity']][field]:raise ValueError('Changed input or settings')
    sources=sorted({*ROOT.joinpath('planner').rglob('*.py'),*Path(__file__).parent.glob('*.py'),
                    *ROOT.joinpath('analysis').glob('*.py'),
                    *ROOT.joinpath('experiment_support').glob('*.py'),
                    ROOT/'experiment_support/benchmark_generators/domain_tradeoffs.py',
                    ROOT/'campaigns/journal_frozenlake_calibration/run.py'})
    hashes={str(p.relative_to(ROOT)):digest(p) for p in sources}
    manifest={'definition':1,'runner_revision':2,'reuse_prior_run':str(prior) if prior else None,'scope':'Bounded exploratory screening, not a finalized benchmark or full ICAPS campaign',
              'workers':2,'memory_kb':6000000,'timeout_seconds':30,'oracle_seconds_per_phase':5,
              'oracle_max_states':2000,'oracle_max_nodes':100000,'repetitions':1,'seed':0,'entries':entries,
              'prp_provenance':provenance(DEFAULT_PLANNER),'source_sha256':hashes,
              'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()}
    atomic_json(directory/'manifest.json',manifest)
    for name in hashes:
        p=directory/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    atomic_json(directory/'status.json',{'state':'running'})
    jobs=[(c,e) for e in entries for c in (('hmax',) if e['extra_blocks'] else ('hmax','lmcut','PRP'))]
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(job,directory,c,e,prior=prior) for c,e in jobs]
            rows=[]
            for f in futures:
                rows.append(f.result());atomic_json(directory/'measurements.json',rows)
        for name,sha in hashes.items():
            if digest(ROOT/name)!=sha:raise ValueError('Source changed')
        for e in entries:
            for field in ('domain','problem'):
                if digest(Path(e[field+'_path']))!=e[field+'_sha256']:raise ValueError('Input changed')
        if provenance(DEFAULT_PLANNER)!=manifest['prp_provenance']:raise ValueError('PRP changed')
        atomic_json(directory/'status.json',{'state':'finished','jobs':len(rows)})
    except Exception as error:
        atomic_json(directory/'status.json',{'state':'failed','error':str(error)});raise


if __name__=='__main__':main()
