"""Small external-PRP study; reuse the established bounded runner and replay."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess

from campaigns.journal_prp_comparison.run import DEFAULT_PLANNER,execute,provenance
from experiment_support.campaigns import read_instances,digest
from experiment_support.execution import atomic_json,run_lock
from .campaign import CAMPAIGN

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=tuple(CAMPAIGN.profiles),default='smoke')
    parser.add_argument('--planner',type=Path,default=DEFAULT_PLANNER)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    entries=read_instances(CAMPAIGN,args.profile)
    sources=[Path('experiment_support/external_job.py'),Path('analysis/prp_replay.py'),
             Path('campaigns/journal_prp_comparison/run.py'),Path('campaigns/journal_prp_comparison/campaign.py'),
             *Path('campaigns/journal_prp_open_rooms').glob('*.py')]
    manifest={'campaign_id':CAMPAIGN.campaign_id,'version':CAMPAIGN.version,'profile':args.profile,
              'timeout_seconds':CAMPAIGN.timeout_seconds,'memory_kb':CAMPAIGN.memory_kb,
              'workers':CAMPAIGN.default_workers,'pythonhashseed':'0',
              'configuration_flags':CAMPAIGN.configurations['PRP'].flags,'instances':entries,
              'planner':str(args.planner),'planner_provenance':provenance(args.planner),
              'boand_source':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'execution_source_sha256':{str(p):digest(ROOT/p) for p in sources},
              'instance_manifest_sha256':digest(CAMPAIGN.instance_manifest),
              'references_sha256':digest(Path(__file__).with_name('references.json'))}
    if args.dry_run:
        print(json.dumps(manifest,indent=2));return
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    directory=ROOT/'runs'/CAMPAIGN.campaign_id/(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%SZ')+'-'+args.profile)
    directory.mkdir(parents=True)
    atomic_json(directory/'manifest.json',manifest)
    for relative in manifest['execution_source_sha256']:
        target=directory/'source'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/relative).read_bytes())
    print(f'Run directory: {directory}',flush=True)
    with run_lock(directory):execute(directory,entries,args.planner,campaign=CAMPAIGN)
    print(f'Finished: {directory}',flush=True)


if __name__=='__main__':main()
