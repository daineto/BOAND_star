"""Matched fixed/adaptive depth screening and explicit longer confirmation."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys
from campaigns.osfond_depth_decision.campaign import CAMPAIGN, VERSION, CONFIGURATIONS, CONFIRM_CONFIGURATIONS
from campaigns.osfond_depth_study.campaign import CASES
from experiment_support import osfond_adaptive_depth_study as base
from experiment_support import osfond_matched as matched
from experiment_support.osfond_calibration import ROOT, sha
from analysis.osfond_heuristic_pilot import summarize, export
from experiment_support.osfond_main import smoke_check


def selection():return dict(base.selection(),campaign=CAMPAIGN,version=VERSION)


def screen_cases(data):
    cases=[]
    for domain in sorted({r['domain'] for r in data['instances']}):
        rows=sorted((r for r in data['instances'] if r['domain']==domain),key=lambda r:int(r['instance'][1:]))
        row=rows[len(rows)//2]
        for level in ('1x','2x'):cases.append((domain,row['instance'],level))
    return list(dict.fromkeys(cases+list(CASES)))


def sources():
    paths=[Path(__file__),ROOT/'analysis/osfond_depth_decision.py',*sorted((ROOT/'campaigns/osfond_depth_decision').glob('*.py'))]
    return dict(base.sources(),**{str(p.relative_to(ROOT)):sha(p) for p in paths})


def manifest(data,directory,smoke=False,*,cases=None,seconds=45,repetitions=1):
    if data!=selection():raise ValueError('Selection changed')
    chosen=[('blocksworld','p1','1x'),('miner','p1','1x')] if smoke else screen_cases(data) if cases is None else cases
    if smoke:seconds=15;repetitions=1
    configurations=CONFIRM_CONFIGURATIONS if cases is not None or smoke else CONFIGURATIONS
    lookup={(r['domain'],r['instance']):r for r in data['instances']}
    jobs=[];rows=[];seen=set()
    for i,(domain,instance,level) in enumerate(chosen):
        row=lookup[domain,instance];budget=next(b for b in row['budgets'] if level in b['levels'])
        key=domain,instance,budget['budget']
        if key in seen:continue
        seen.add(key);rows.append(dict(row,budgets=[budget]))
        for rep in range(repetitions):
            shift=(i+rep)%len(configurations)
            for cfg in configurations[shift:]+configurations[:shift]:
                folder=directory/f'repeat{rep}'/domain/instance/f'budget{budget["budget"]}'/cfg
                jobs.append(dict(domain=domain,instance=f'{instance}-repeat{rep}',original_instance=instance,
                    repetition=rep,algorithm='joint',heuristic=cfg,budget=budget['budget'],level=budget['level'],
                    levels=budget['levels'],normalization=row['reference']['kind'],
                    initial_utility=str(row['initial_utility']),maximum_utility=str(row['maximum_utility']),
                    folder=str(folder),command=[sys.executable,'-m','experiment_support.osfond_adaptive_worker',
                        '--configuration',cfg,str(ROOT/row['domain_path']),str(ROOT/row['problem_path']),
                        '--budget',str(budget['budget']),'--algorithm','joint','--heuristic','andor',
                        '--cooperative-seconds',str(seconds-5),'--output',str(folder/'result.json')]))
    return dict(campaign=CAMPAIGN,version=VERSION,profile='smoke' if smoke else 'screen' if cases is None else 'confirmation',
        repetitions=repetitions,workers=4,memory_kb=6000000,timeout_seconds=seconds,
        cooperative_whole_job_seconds=seconds-5,algorithms={'joint':'joint-frontier-v1'},
        heuristics={c:dict(rule_version='completed-depth-selection-v1') for c in configurations},
        grounder='downward-direct',utility_seed=0,budget_semantics='cmax',source_sha256=sources(),
        instances=rows,jobs=jobs,declared_cases=chosen,
        order='Each repeated query interleaves all rules; first rule rotates.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke',action='store_true');parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--cases',type=Path);parser.add_argument('--seconds',type=int,default=45)
    parser.add_argument('--repetitions',type=int,default=1);args=parser.parse_args()
    if args.seconds<10 or args.repetitions<1:parser.error('Invalid limits')
    cases=json.loads(args.cases.read_text()) if args.cases else None
    configurations=CONFIRM_CONFIGURATIONS if cases is not None or args.smoke else CONFIGURATIONS
    build=partial(manifest,cases=cases,seconds=args.seconds,repetitions=args.repetitions)
    data=selection()
    if args.dry_run:print(json.dumps(build(data,Path('/RUN'),args.smoke),indent=2));return
    run,report=matched.run(data,ROOT/'campaigns/osfond_main/instances.json',args.smoke,
        build_manifest=build,source_hashes=sources,collect_result=base.collect,
        summarize_results=partial(summarize,heuristics=configurations),
        smoke_check=partial(smoke_check,heuristics=configurations))
    export(run,ROOT/'outputs/osfond-depth-decision'/run.name,
           expected_campaign=(CAMPAIGN,VERSION),heuristics=configurations)

if __name__=='__main__':main()
