"""Bounded four-method main comparison on the approved frozen OS/FOND inputs."""
import json
import os
from pathlib import Path
import platform
import sys

from analysis.osfond_main import summarize
from campaigns.osfond_main.campaign import (CAMPAIGN, VERSION, HEURISTICS, ABLATION_HEURISTICS,
    PREFLIGHT_HEURISTICS, PREFLIGHT_VERSION, PREFLIGHT_LEVELS,
    WORKERS, MEMORY_KB, PROFILES, SMOKE_INSTANCES)
from campaigns.osfond_main.freeze import selection as approved_selection
from experiment_support import osfond_matched as matched
from experiment_support.osfond_calibration import ROOT, sha
from experiment_support.osfond_campaign_lookahead import collect, configuration, metadata, arguments
from planner.osfond.heuristics import HEURISTIC_VERSIONS


def sources():
    extra = [Path(__file__), *sorted((ROOT/'analysis').glob('osfond_main*.py')),
             ROOT/'analysis/osfond_heuristic_pilot.py',
             ROOT/'experiment_support/osfond_campaign_lookahead.py',
             ROOT/'experiment_support/osfond_heuristic_pilot.py',
             ROOT/'experiment_support/external_job.py',
             ROOT/'experiment_support/execution.py',
             *sorted((ROOT/'campaigns/osfond_main').glob('*.py')),
             ROOT/'campaigns/osfond_main/instances.json',
             ROOT/'campaigns/osfond_full_suite/selection.py',
             ROOT/'campaigns/osfond_full_suite/evaluation-selection-v2.json']
    return dict(matched.sources(), **{str(p.relative_to(ROOT)): sha(p) for p in extra})


def manifest(selection, directory, smoke=False, *, ablation=False, preflight=False, adaptive=False, utility_sum=False, workers=WORKERS,
             memory_kb=MEMORY_KB, time_limit=None, cooperative_seconds=None, andor_lookahead=None, lookahead_depth=None):
    if selection != approved_selection():
        raise ValueError('Main selection differs from approved frozen definition')
    if sum(map(bool,(ablation,preflight,adaptive,utility_sum)))>1:
        raise ValueError('Preflight, ablation, adaptive and utility-sum are separate profiles')
    mode=andor_lookahead or ('adaptive' if adaptive else 'fixed')
    if adaptive and mode!='adaptive':
        raise ValueError('The adaptive supplement requires adaptive lookahead')
    setting = configuration(mode,lookahead_depth)
    profile = dict(PROFILES['preflight' if preflight else 'smoke' if smoke else 'paper'])
    if time_limit is not None:
        profile['whole_seconds'] = time_limit
        profile['cooperative_seconds'] = max(time_limit * 0.9, time_limit - 10)
    if cooperative_seconds is not None:
        profile['cooperative_seconds'] = cooperative_seconds
    if (workers < 1 or memory_kb < 1 or profile['whole_seconds'] <= 0 or
            not 0 < profile['cooperative_seconds'] < profile['whole_seconds']):
        raise ValueError('Require positive workers/memory and 0 < cooperative time < whole time')
    rows = selection['instances']
    heuristics = ('utility-sum',) if utility_sum else ('andor',) if adaptive else PREFLIGHT_HEURISTICS if preflight else ABLATION_HEURISTICS if ablation else HEURISTICS
    if ablation or preflight:
        rows = [r for r in rows if f"{r['domain']}/{r['instance']}" in selection['ablation_instances']]
    if preflight:
        rows = [dict(r, budgets=[b for b in r['budgets'] if set(b['levels']) & set(PREFLIGHT_LEVELS)]) for r in rows]
    if smoke:
        rows = [r for r in rows if (r['domain'], r['instance']) in SMOKE_INSTANCES]
    jobs = []
    for i, row in enumerate(rows):
        for j, budget in enumerate(row['budgets']):
            shift = (i+j) % len(heuristics)
            for h in heuristics[shift:] + heuristics[:shift]:
                folder = directory/row['domain']/row['instance']/f'budget{budget["budget"]}'/h
                jobs.append(dict(domain=row['domain'], instance=row['instance'],
                    algorithm='joint', heuristic=h, guidance=metadata(h,setting), budget=budget['budget'],
                    level=budget['level'], levels=budget['levels'],
                    normalization=row['reference']['kind'],
                    initial_utility=str(row['initial_utility']),
                    maximum_utility=str(row['maximum_utility']), folder=str(folder),
                    command=[sys.executable, '-m', 'planner.osfond.matched_worker',
                        str(ROOT/row['domain_path']), str(ROOT/row['problem_path']),
                        '--budget', str(budget['budget']), '--algorithm', 'joint',
                        '--heuristic', h, '--cooperative-seconds',
                        str(profile['cooperative_seconds']), '--output', str(folder/'result.json')] + arguments(h,setting)))
    return dict(schema_version=1, campaign=CAMPAIGN, version=VERSION,
        selection_version=selection['selection_version'],
        evaluation_selection_sha256=selection['evaluation_selection_sha256'],
        profile=(('utility-sum-smoke' if smoke else 'utility-sum') if utility_sum else
                 ('adaptive-smoke' if smoke else 'adaptive') if adaptive else
                 ('preflight-smoke' if smoke else 'preflight') if preflight else
                 ('ablation-smoke' if smoke else 'ablation') if ablation else ('smoke' if smoke else 'paper')),
        andor_lookahead=setting,
        preflight_version=PREFLIGHT_VERSION if preflight else None,
        workers=workers, memory_kb=memory_kb,
        timeout_seconds=profile['whole_seconds'],
        cooperative_whole_job_seconds=profile['cooperative_seconds'],
        algorithms={'joint': 'joint-frontier-v1'}, heuristic=None,
        heuristics={h: metadata(h,setting) for h in heuristics},
        grounder='downward-direct', checkpoint_version='replayed-frontier-v1',
        budget_semantics='cmax', utility_seed=0, pythonhashseed='0',
        machine=dict(hostname=platform.node(), platform=platform.platform(),
                     architecture=platform.machine(), logical_cpus=os.cpu_count()),
        source_sha256=sources(), instances=rows, jobs=jobs,
        order='Methods interleaved; first method rotates by task and budget index.')


def smoke_check(records, *, heuristics=HEURISTICS):
    if any(not r['search_complete'] for r in records):
        raise ValueError('Main smoke requires every search to complete')
    summarize(records, heuristics=heuristics)


def run(selection, path, smoke=False, **options):
    from functools import partial
    from experiment_support.execution import atomic_json
    heuristics = (('utility-sum',) if options.get('utility_sum') else
                  ('andor',) if options.get('adaptive') else
                  PREFLIGHT_HEURISTICS if options.get('preflight') else
                  ABLATION_HEURISTICS if options.get('ablation') else HEURISTICS)
    built = {}

    def build(data, directory, is_smoke):
        result = manifest(data, directory, is_smoke, **options)
        built['directory'] = directory
        return result

    try:
        return matched.run(selection, path, smoke, build_manifest=build,
            source_hashes=sources, collect_result=collect,
            summarize_results=partial(summarize, heuristics=heuristics),
            smoke_check=partial(smoke_check, heuristics=heuristics))
    except BaseException as error:
        # The shared runner marks job interruptions itself. A final validation
        # failure must also stop advertising a live controller on this profile.
        directory = built.get('directory')
        status = directory/'status.json' if directory else None
        if status and status.exists() and json.loads(status.read_text()).get('state') == 'running':
            atomic_json(status, dict(state='validation-failed', error=f'{type(error).__name__}: {error}'))
        raise
