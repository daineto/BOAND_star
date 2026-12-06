"""Heuristic-specific manifests/collection using the durable isolated executor."""
import json,sys
from pathlib import Path
from analysis.osfond_heuristic_pilot import summarize
from campaigns.osfond_heuristic_pilot.campaign import CAMPAIGN,VERSION,HEURISTICS,SMOKE_DOMAINS
from experiment_support import osfond_matched as matched
from experiment_support.osfond_calibration import ROOT,sha
from planner.osfond.heuristics import HEURISTIC_VERSIONS


def sources():
    extra=[Path(__file__),ROOT/'analysis/osfond_heuristic_pilot.py',
        *sorted((ROOT/'campaigns/osfond_heuristic_pilot').glob('*.py')),
        ROOT/'campaigns/osfond_heuristic_pilot/instances.json']
    return dict(matched.sources(),**{str(p.relative_to(ROOT)):sha(p) for p in extra})


def manifest(selection,directory,smoke=False):
    if (selection.get('campaign'),selection.get('version')) != (CAMPAIGN,VERSION):
        raise ValueError('Wrong heuristic selection')
    # Reuse envelope/provenance conventions; selection and jobs are this campaign's.
    legacy=dict(selection,campaign=matched.CAMPAIGN,version=matched.VERSION)
    data=matched.manifest(legacy,directory,smoke)
    rows=selection['instances']
    if smoke:rows=[r for r in rows if r['domain'] in SMOKE_DOMAINS and r['source_selection_role']=='smallest']
    jobs=[]
    for i,row in enumerate(rows):
        for j,budget in enumerate(row['budgets']):
            shift=(i+j)%len(HEURISTICS);order=HEURISTICS[shift:]+HEURISTICS[:shift]
            for h in order:
                folder=directory/row['domain']/row['instance']/f'budget{budget["budget"]}'/h
                jobs.append(dict(domain=row['domain'],instance=row['instance'],algorithm='joint',heuristic=h,
                    budget=budget['budget'],level=budget['level'],levels=budget['levels'],normalization=row['reference']['kind'],
                    initial_utility=str(row['initial_utility']),maximum_utility=str(row['maximum_utility']),
                    folder=str(folder),command=[sys.executable,'-m','planner.osfond.matched_worker',str(ROOT/row['domain_path']),str(ROOT/row['problem_path']),
                        '--budget',str(budget['budget']),'--algorithm','joint','--heuristic',h,
                        '--cooperative-seconds',str(data['cooperative_whole_job_seconds']),'--output',str(folder/'result.json')]))
    data.update(campaign=CAMPAIGN,version=VERSION,instances=rows,jobs=jobs,
        algorithms={'joint':'joint-frontier-v1'},heuristic=None,
        heuristics={h:dict(version=HEURISTIC_VERSIONS[h],lookahead_depth=2 if h=='andor' else None) for h in HEURISTICS},
        source_sha256=sources(),order='Heuristic triples interleaved; first configuration rotates by task and budget index.')
    return data


def collect(item):
    row=matched.collect(item,heuristic=HEURISTIC_VERSIONS[item['heuristic']])
    result=json.loads((Path(item['folder'])/'result.json').read_text()) if (Path(item['folder'])/'result.json').exists() else {}
    expected=2 if item['heuristic']=='andor' else None
    if result.get('answers') and result.get('lookahead_depth') != expected:
        raise ValueError('Lookahead-depth provenance mismatch')
    row.update(lookahead_depth=result.get('lookahead_depth'),heuristic_cache=result.get('heuristic_cache'))
    return row


def smoke_check(records):
    if any(not r['search_complete'] for r in records):raise ValueError('Heuristic smoke incomplete')
    summarize(records)


def run(selection,path,smoke=False):
    return matched.run(selection,path,smoke,build_manifest=manifest,source_hashes=sources,
        collect_result=collect,summarize_results=summarize,smoke_check=smoke_check)
