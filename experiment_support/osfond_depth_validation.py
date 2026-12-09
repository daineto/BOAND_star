"""Run the looser adaptive quota on every previously frozen screen query."""
import argparse
from functools import partial
import json
from pathlib import Path
from analysis.osfond_heuristic_pilot import summarize,export
from campaigns.osfond_depth_validation.campaign import CAMPAIGN,VERSION,CONFIGURATIONS
from experiment_support import osfond_depth_decision as decision,osfond_matched as matched
from experiment_support.osfond_calibration import ROOT,sha
from experiment_support.osfond_main import smoke_check


def selection():return dict(decision.selection(),campaign=CAMPAIGN,version=VERSION)


def sources():
    paths=[Path(__file__),ROOT/'analysis/osfond_depth_validation.py',*sorted((ROOT/'campaigns/osfond_depth_validation').glob('*.py'))]
    return dict(decision.sources(),**{str(p.relative_to(ROOT)):sha(p) for p in paths})


def manifest(data,directory,smoke=False):
    if data!=selection():raise ValueError('Selection changed')
    cases=[('blocksworld','p1','1x'),('miner','p1','1x')] if smoke else decision.screen_cases(data)
    result=decision.manifest(decision.selection(),directory,cases=cases,seconds=15 if smoke else 45)
    result.update(campaign=CAMPAIGN,version=VERSION,profile='smoke' if smoke else 'broad-check',
        jobs=[j for j in result['jobs'] if j['heuristic'] in CONFIGURATIONS],
        heuristics={c:result['heuristics'][c] for c in CONFIGURATIONS},source_sha256=sources())
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--smoke',action='store_true');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    data=selection()
    if args.dry_run:print(json.dumps(manifest(data,Path('/RUN'),args.smoke),indent=2));return
    run,report=matched.run(data,ROOT/'campaigns/osfond_main/instances.json',args.smoke,
        build_manifest=manifest,source_hashes=sources,collect_result=decision.base.collect,
        summarize_results=partial(summarize,heuristics=CONFIGURATIONS),
        smoke_check=partial(smoke_check,heuristics=CONFIGURATIONS))
    export(run,ROOT/'outputs/osfond-depth-validation'/run.name,
        expected_campaign=(CAMPAIGN,VERSION),heuristics=CONFIGURATIONS)

if __name__=='__main__':main()
