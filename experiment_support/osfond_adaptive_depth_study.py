"""Matched bounded measurements of fixed and experimental adaptive depth rules."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

from analysis.osfond_heuristic_pilot import summarize as compare, export as export_records
from campaigns.osfond_main.freeze import selection as main_selection
from campaigns.osfond_adaptive_depth_study.campaign import CAMPAIGN, VERSION, CONFIGURATIONS, REPETITIONS
from campaigns.osfond_depth_study.campaign import CASES
from experiment_support import osfond_matched as matched
from experiment_support.osfond_calibration import ROOT,sha
from experiment_support.osfond_main import sources as main_sources
from experiment_support.osfond_main import smoke_check


def selection():return dict(main_selection(),campaign=CAMPAIGN,version=VERSION)


def sources():
    extra=[Path(__file__),ROOT/'experiment_support/osfond_adaptive_worker.py',
           ROOT/'analysis/osfond_adaptive_depth.py',ROOT/'analysis/osfond_heuristic_pilot.py',
           ROOT/'campaigns/osfond_depth_study/campaign.py',
           *sorted((ROOT/'campaigns/osfond_adaptive_depth_study').glob('*.py'))]
    return dict(main_sources(),**{str(p.relative_to(ROOT)):sha(p) for p in extra})


def manifest(data,directory,smoke=False, *, boundary_check=False):
    if data!=selection():raise ValueError('Adaptive study selection changed')
    if smoke and boundary_check:raise ValueError('Choose smoke or boundary check')
    lookup={(r['domain'],r['instance']):r for r in data['instances']}
    chosen=(CASES[-1],) if boundary_check else (CASES[1],CASES[6]) if smoke else CASES
    repetitions=5 if boundary_check else 1 if smoke else REPETITIONS
    jobs=[];rows=[]
    for i,(domain,instance,level) in enumerate(chosen):
        row=lookup[domain,instance];budget=next(b for b in row['budgets'] if level in b['levels']);rows.append(dict(row,budgets=[budget]))
        for rep in range(repetitions):
            shift=(i+rep)%len(CONFIGURATIONS)
            # Repetition enters instance ID only in comparison/grouping metadata;
            # frozen PDDL remains the same task and is pinned independently.
            for cfg in CONFIGURATIONS[shift:]+CONFIGURATIONS[:shift]:
                folder=directory/f'repeat{rep}'/domain/instance/cfg
                jobs.append(dict(domain=domain,instance=f'{instance}-repeat{rep}',original_instance=instance,
                    repetition=rep,algorithm='joint',heuristic=cfg,budget=budget['budget'],
                    level=budget['level'],levels=budget['levels'],normalization=row['reference']['kind'],
                    initial_utility=str(row['initial_utility']),maximum_utility=str(row['maximum_utility']),
                    folder=str(folder),command=[sys.executable,'-m','experiment_support.osfond_adaptive_worker',
                        '--configuration',cfg,str(ROOT/row['domain_path']),str(ROOT/row['problem_path']),
                        '--budget',str(budget['budget']),'--algorithm','joint','--heuristic','andor',
                        '--cooperative-seconds','10','--output',str(folder/'result.json')]))
    return dict(campaign=CAMPAIGN,version=VERSION,profile='boundary-check' if boundary_check else 'smoke' if smoke else 'study',
        repetitions=repetitions,
        workers=4,memory_kb=6000000,timeout_seconds=15,cooperative_whole_job_seconds=10,
        algorithms={'joint':'joint-frontier-v1'},heuristics={c:dict(rule_version='completed-depth-selection-v1') for c in CONFIGURATIONS},
        heuristic=None,grounder='downward-direct',utility_seed=0,budget_semantics='cmax',
        source_sha256=sources(),instances=rows,jobs=jobs,
        order='Each repeated query interleaves all rules; first rule rotates.')


def collect(item):
    row=matched.collect(item,heuristic='andor-utility-loss-v1')
    path=Path(item['folder'])/'result.json';result=json.loads(path.read_text()) if path.exists() else {}
    if result.get('answers') and (result.get('experimental_configuration')!=item['heuristic'] or result.get('adaptive_rule_version')!='completed-depth-selection-v1'):
        raise ValueError('Adaptive rule provenance mismatch')
    row['adaptive_statistics']=result.get('adaptive_statistics')
    return row


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    profile=parser.add_mutually_exclusive_group();profile.add_argument('--smoke',action='store_true');profile.add_argument('--boundary-check',action='store_true')
    parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    data=selection();path=ROOT/'campaigns/osfond_main/instances.json'
    build=partial(manifest,boundary_check=args.boundary_check)
    if args.dry_run:print(json.dumps(build(data,Path('/RUN'),args.smoke),indent=2))
    else:
        run,report=matched.run(data,path,args.smoke,build_manifest=build,source_hashes=sources,
            collect_result=collect,summarize_results=partial(compare,heuristics=CONFIGURATIONS),
            smoke_check=partial(smoke_check,heuristics=CONFIGURATIONS))
        export_records(run,ROOT/'outputs/osfond-adaptive-depth-study'/run.name,
                       expected_campaign=(CAMPAIGN,VERSION),heuristics=CONFIGURATIONS)
