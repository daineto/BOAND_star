"""Calibrate 24 predeclared quality candidates, not a frozen paper campaign."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from experiment_support.benchmark_generators.quality_families import generate
from experiment_support.execution import atomic_json, run_lock
from planner.backends.grounding import translator_provenance
from experiment_support.campaigns import digest
from campaigns.journal_frozenlake_calibration.run import job, ROOT

CASES = (
    *[('responders', dict(distance=d, victims=n)) for d in (1,2,4) for n in (1,2)],
    *[('tires', dict(detour=d, fallback=f)) for d,f in ((4,4),(5,4),(5,5),(6,4),(6,5),(6,6))],
    *[('truck', dict(risky=r, safe=s)) for r,s in ((2,4),(3,5),(3,6),(4,6),(4,7),(4,8))],
    *[('elevators', dict(width=w, shaft=a, floors=h)) for w,a in ((7,3),(8,4),(9,4)) for h in (2,3)],
)


# Version 3 uses a completed Elevator LM-cut anchor; hmax confirms the other three families.
ANCHORS = (CASES[0], CASES[6], CASES[12], ('elevators', dict(width=8, shaft=4, floors=2)))


def oracle(entry, directory):
    target = directory/'oracles'/(entry['identity']+'.json')
    command = [sys.executable,'-m','analysis.fond_upstream_screen','unused','unused','--worker',
               entry['domain_path'],entry['problem_path']]
    try:
        run = subprocess.run(command,capture_output=True,text=True,timeout=10,check=False)
        result = json.loads(run.stdout) if run.returncode == 0 else dict(status='error',returncode=run.returncode,stderr=run.stderr)
    except subprocess.TimeoutExpired:
        result = dict(status='unknown_timeout')
    atomic_json(target,dict(command=command,**result))
    return result


def prepare(directory, profile="calibration", *, cases=None, timeout_seconds=15, definition=3, confirmations=None):
    directory.mkdir(parents=True,exist_ok=False)
    (directory/'oracles').mkdir()
    entries=[]
    if cases is None:
        cases = CASES if profile == 'calibration' else ANCHORS
    if confirmations is None:
        confirmations = ANCHORS[:3]
    for family, params in cases:
        label=family+'-'+ '-'.join(f'{k}{v}' for k,v in params.items())
        record=generate(family,directory/'inputs'/label,**params)
        entries.append(dict(record,identity=record['instance'],case=(family,0,0),
                            timeout_seconds=timeout_seconds,expected_front=[],check_expected_front=False,
                            replay_module='analysis.original_pddl_replay_job'))
    source_paths=sorted({*ROOT.joinpath('planner').rglob('*.py'),
                         *ROOT.joinpath('analysis').glob('*.py'),
                         *ROOT.joinpath('experiment_support').glob('*.py'),
                         *Path(__file__).parent.glob('*.py'),
                         ROOT/'experiment_support/benchmark_generators/quality_families.py',
                         ROOT/'experiment_support/benchmark_generators/domain_tradeoffs.py',
                         ROOT/'campaigns/journal_frozenlake_calibration/run.py'})
    hashes={str(p.relative_to(ROOT)):digest(p) for p in source_paths}
    manifest=dict(definition=definition,profile=profile,native_provenance=translator_provenance(),scope=f'Exploratory {len(entries)}-case calibration, not a frozen suite or timing comparison',
                  workers=2,memory_kb=6000000,timeout_seconds=timeout_seconds,seed=0,hashseed=0,
                  oracle=dict(phase_seconds=2,wall_seconds=10,max_states=2000,max_bindings=100000,max_nodes=20000),
                  configurations=['lmcut'],hmax_confirmation=[dict(family=f,parameters=p) for f,p in confirmations],
                  repetitions=1,entries=entries,source_sha256=hashes,
                  revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    atomic_json(directory/'manifest.json',manifest)
    for relative in hashes:
        p=directory/'source'/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/relative).read_bytes())
    return manifest


def execute(directory,manifest):
    with run_lock(directory):
        atomic_json(directory/'status.json',dict(state='running',started=datetime.now(timezone.utc).isoformat()))
        try:
            # References are sequential; each child applies its own memory limit.
            references={}
            for e in manifest['entries']:
                r=oracle(e,directory); references[e['identity']]=r
                if r['status']=='error':raise ValueError(f'Oracle failed: {e["identity"]}: {r}')
                print('reference',e['identity'],r['status'],r.get('result',{}).get('front'),flush=True)
                if r['status']=='exact':
                    e.update(check_expected_front=True,expected_front=[[b,999999 if w=='infinity' else w] for b,w in r['result']['front']])
            atomic_json(directory/'resolved-entries.json',manifest['entries'])
            jobs=[('lmcut',e) for e in manifest['entries']]
            jobs += [('hmax',next(e for e in manifest['entries'] if e['family']==confirmation['family'] and all(e['parameters'][k]==v for k,v in confirmation['parameters'].items()))) for confirmation in manifest['hmax_confirmation']]
            rows=[]
            with ThreadPoolExecutor(max_workers=manifest['workers']) as pool:
                futures=[pool.submit(job,directory,c,e) for c,e in jobs]
                for f in futures:
                    rows.append(f.result());atomic_json(directory/'measurements.json',rows)
            if translator_provenance()!=manifest['native_provenance']:raise ValueError('Native dependency changed')
            for relative,sha in manifest['source_sha256'].items():
                if digest(ROOT/relative)!=sha:raise ValueError(f'Source changed: {relative}')
            for e in manifest['entries']:
                for field in ('domain','problem'):
                    if digest(Path(e[field+'_path']))!=e[field+'_sha256']:raise ValueError('Input changed')
            atomic_json(directory/'status.json',dict(state='finished',jobs=len(rows)))
        except Exception as error:
            atomic_json(directory/'status.json',dict(state='failed',error=str(error)))
            raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--profile',choices=('smoke','calibration'),default='calibration')
    args=parser.parse_args()
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    if os.environ.get('BOAND_PROGRESS')=='1':raise ValueError('Disable diagnostic sampling for calibration')
    directory=args.directory.resolve(); manifest=prepare(directory,args.profile)
    print(directory,flush=True)
    if args.dry_run:return
    execute(directory,manifest)


if __name__=='__main__':main()
