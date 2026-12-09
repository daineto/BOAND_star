"""Portable bounded repeated baseline and paired validation controls."""
from functools import partial
import json
import os
from pathlib import Path
import platform
import sys

from analysis.osfond_repeated_main import summarize
from campaigns.osfond_main.freeze import selection as main_selection
from campaigns.osfond_main.campaign import SMOKE_INSTANCES
from campaigns.osfond_repeated_main.campaign import CAMPAIGN, VERSION, PROFILES, WORKERS, MEMORY_KB
from experiment_support import osfond_matched as matched
from experiment_support.osfond_calibration import ROOT,sha
from experiment_support.osfond_main import sources as main_sources
from experiment_support.execution import atomic_json
from experiment_support.osfond_campaign_lookahead import configuration,metadata,arguments,collect as collect_configured


def selection():
    frozen=json.loads((ROOT/'campaigns/osfond_main/instances.json').read_text())
    if frozen!=main_selection():raise ValueError('Main frozen manifest differs from approved selection')
    return dict(frozen,campaign=CAMPAIGN,version=VERSION)


def sources():
    paths=[Path(__file__),ROOT/'analysis/osfond_repeated_main.py',
           ROOT/'analysis/osfond_repeated_comparison.py',
           *sorted((ROOT/'campaigns/osfond_repeated_main').glob('*.py'))]
    return dict(main_sources(),**{str(p.relative_to(ROOT)):sha(p) for p in paths})


def manifest(data,directory,smoke=False, *, preflight=False,workers=WORKERS,memory_kb=MEMORY_KB,time_limit=None,cooperative_seconds=None,andor_lookahead='adaptive',lookahead_depth=None):
    if data!=selection():raise ValueError('Repeated baseline selection differs from approved definition')
    setting=configuration(andor_lookahead,lookahead_depth);guidance=metadata('andor',setting)
    whole,coop=PROFILES['preflight' if preflight else 'smoke' if smoke else 'paper']
    if time_limit is not None:whole=time_limit;coop=max(whole*0.9,whole-10)
    if cooperative_seconds is not None:coop=cooperative_seconds
    if workers<1 or memory_kb<1 or whole<=0 or not 0<coop<whole:raise ValueError('Invalid resource limits')
    rows=data['instances']
    if preflight:
        rows=[dict(r,budgets=[b for b in r['budgets'] if set(b['levels']) & {'1x','2x'}])
              for r in rows if f"{r['domain']}/{r['instance']}" in data['ablation_instances']]
    if smoke:rows=[r for r in rows if (r['domain'],r['instance']) in SMOKE_INSTANCES]
    algorithms={'joint':'joint-frontier-v1','repeated':'repeated-constrained-v1'} if preflight else {'repeated':'repeated-constrained-v1'}
    jobs=[]
    for i,r in enumerate(rows):
        for j,b in enumerate(r['budgets']):
            order=tuple(algorithms)
            if (i+j)%2:order=order[::-1]
            for algorithm in order:
                folder=directory/r['domain']/r['instance']/f'budget{b["budget"]}'/algorithm
                jobs.append(dict(domain=r['domain'],instance=r['instance'],algorithm=algorithm,guidance=guidance,
                    budget=b['budget'],level=b['level'],levels=b['levels'],normalization=r['reference']['kind'],
                    initial_utility=str(r['initial_utility']),maximum_utility=str(r['maximum_utility']),folder=str(folder),
                    command=[sys.executable,'-m','planner.osfond.matched_worker',str(ROOT/r['domain_path']),str(ROOT/r['problem_path']),
                             '--budget',str(b['budget']),'--algorithm',algorithm,'--heuristic','andor',
                             '--cooperative-seconds',str(coop),'--output',str(folder/'result.json')]+arguments('andor',setting)))
    return dict(campaign=CAMPAIGN,version=VERSION,profile=('preflight-smoke' if smoke else 'preflight') if preflight else ('smoke' if smoke else 'paper'),
        workers=workers,memory_kb=memory_kb,timeout_seconds=whole,cooperative_whole_job_seconds=coop,
        algorithms=algorithms,heuristic=guidance['version'],lookahead_depth=guidance['lookahead_depth'],
        andor_lookahead=setting,
        grounder='downward-direct',budget_semantics='cmax',utility_seed=0,pythonhashseed='0',
        selection_version=data['selection_version'],evaluation_selection_sha256=data['evaluation_selection_sha256'],
        machine=dict(hostname=platform.node(),platform=platform.platform(),architecture=platform.machine(),logical_cpus=os.cpu_count()),
        source_sha256=sources(),instances=rows,jobs=jobs,
        order='Fresh paired joint/repeated controls only in preflight; first algorithm alternates by query.')


def collect(item):
    row=collect_configured(item)
    row['heuristic']='andor'
    return row


def run(data,path,smoke=False,**options):
    built={}
    def build(data,directory,is_smoke):
        result=manifest(data,directory,is_smoke,**options);built['directory']=directory;return result
    def check(records):
        if any(not r['search_complete'] for r in records):raise ValueError('Repeated smoke incomplete')
        summarize(records)
    try:
        return matched.run(data,path,smoke,build_manifest=build,source_hashes=sources,
            collect_result=collect,summarize_results=summarize,smoke_check=check)
    except BaseException as error:
        directory=built.get('directory');status=directory/'status.json' if directory else None
        if status and status.exists() and json.loads(status.read_text()).get('state')=='running':
            atomic_json(status,dict(state='validation-failed',error=f'{type(error).__name__}: {error}'))
        raise
