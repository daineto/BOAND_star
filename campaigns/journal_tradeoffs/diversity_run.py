"""Bounded three-planner execution of the fixed diversity-v2 manifest."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess

from experiment_support.campaigns import read_instances,input_path,digest
from experiment_support.execution import atomic_json,run_lock
from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER,provenance
from campaigns.journal_prp_comparison.campaign import ExternalConfiguration
from campaigns.journal_frozenlake_calibration.run import job
from .diversity import CAMPAIGN,BASE

ROOT=Path(__file__).resolve().parents[2]


def prepare(profile):
    inputs=read_instances(CAMPAIGN,profile)
    references=json.loads((BASE/'diversity-references.json').read_text())['instances']
    entries=[]
    for entry in inputs:
        reference=references[entry['instance']]
        entries.append({**entry,'identity':entry['instance'],'case':(reference['family'],0,0),
                        'domain_path':str(input_path(entry['domain_path'])),
                        'problem_path':str(input_path(entry['problem_path'])),
                        'geometry':reference['geometry'],'expected_front':reference['costs'],
                        'original_pddl_replay':True,'resource_limited_tier':reference['resource_limited_tier']})
    return entries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=('smoke','diversity'),default='diversity')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--directory',type=Path)
    args=parser.parse_args()
    entries=prepare(args.profile)
    sources=sorted({*ROOT.joinpath('planner').rglob('*.py'),*BASE.glob('*.py'),
                    *ROOT.joinpath('analysis').glob('*.py'),
                    *ROOT.joinpath('experiment_support').glob('*.py'),
                    ROOT/'campaigns/journal_frozenlake_calibration/run.py'})
    hashes={str(p.relative_to(ROOT)):digest(p) for p in sources}
    manifest={'campaign_id':'journal_tradeoffs','definition':2,'dataset':'diversity-v2','profile':args.profile,
              'workers':4,'timeout_seconds':600,'memory_kb':6000000,'seed':0,'repetitions':1,
              'selection':'Fixed, reviewed 16-instance mixed suite; no adaptive stopping or removal',
              'entries':entries,'configurations':('hmax','lmcut','PRP'),
              'boand_flags':{name:configuration.flags for name,configuration in CAMPAIGN.configurations.items()},
              'prp_flags':ExternalConfiguration().flags,
              'prp_provenance':provenance(DEFAULT_PLANNER),'source_sha256':hashes,
              'instance_manifest_sha256':digest(CAMPAIGN.instance_manifest),
              'references_sha256':digest(BASE/'diversity-references.json'),
              'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
              'progress_diagnostics':False}
    if args.dry_run:
        print(json.dumps(manifest,indent=2));return
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    if os.environ.get('BOAND_PROGRESS')=='1':raise ValueError('Diversity measurements require diagnostics disabled')
    directory=(args.directory or ROOT/'runs/journal_tradeoffs_diversity'/
               (datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+args.profile)).resolve()
    directory.mkdir(parents=True,exist_ok=False)
    atomic_json(directory/'manifest.json',manifest)
    for relative in hashes:
        target=directory/'source'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/relative).read_bytes())
    print(directory,flush=True)
    with run_lock(directory):
        atomic_json(directory/'status.json',{'state':'running'})
        try:
            jobs=[(configuration,entry) for entry in entries for configuration in ('hmax','lmcut','PRP')]
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures=[pool.submit(job,directory,c,e) for c,e in jobs]
                rows=[]
                for f in futures:
                    rows.append(f.result());atomic_json(directory/'measurements.json',rows)
            if any(digest(ROOT/p)!=h for p,h in hashes.items()):raise ValueError('Source changed')
            if provenance(DEFAULT_PLANNER)!=manifest['prp_provenance']:raise ValueError('PRP changed')
            read_instances(CAMPAIGN,args.profile)
            if digest(BASE/'diversity-references.json')!=manifest['references_sha256']:raise ValueError('References changed')
            atomic_json(directory/'status.json',{'state':'finished','jobs':len(rows)})
        except Exception as error:
            atomic_json(directory/'status.json',{'state':'failed','error':str(error)});raise


if __name__=='__main__':main()
