"""Exact small-policy bound checks and descriptive depth-study aggregation."""
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import product
import random
from statistics import median

from analysis.osfond_heuristic_candidates import random_task
from analysis.osfond_replay import replay_policy
from analysis.osfond_matched import frontier
from planner.osfond.heuristics import AndOrUtilityBounds


def oracle_study(count=100, seed=2910, depths=(0,1,2,3,4)):
    rng=random.Random(seed)
    totals={d:dict(worst_exact=0,best_exact=0,worst_stronger=0,best_stronger=0,
                   worst_gap=Fraction(0),best_gap=Fraction(0)) for d in depths}
    maps=feasible_checks=cases=0
    rows=[]
    for index in range(count):
        task=random_task(rng,index)
        states=[frozenset({f's{s}'}) for s in range(4)]
        choices=[[None]+[a.name for a in task.actions(s) if a.kind=='original'] for s in states]
        policies=[]
        for decisions in product(*choices):
            maps+=1
            try:
                policies.append(replay_policy(task,{s:a for s,a in zip(states,decisions) if a is not None}))
            except ValueError:
                pass
        for budget in (0,Fraction(1,2),1,2,4):
            feasible=[p for p in policies if p[1]<=budget]
            feasible_checks+=len(feasible);cases+=1
            exact=(min(task.maximum_utility-p[2] for p in feasible),
                   min(task.maximum_utility-p[3] for p in feasible))
            previous=None
            for depth in depths:
                model=AndOrUtilityBounds(task,depth=depth)
                bound=model.estimate(task.initial_state,budget)
                if any(h>v for h,v in zip(bound,exact)):
                    raise ValueError('Oracle admissibility violation')
                if previous is not None and any(h<p for h,p in zip(bound,previous)):
                    raise ValueError('Depth monotonicity violation')
                t=totals[depth]
                t['worst_exact']+=bound.worst==exact[0];t['best_exact']+=bound.best==exact[1]
                t['worst_stronger']+=previous is not None and bound.worst>previous[0]
                t['best_stronger']+=previous is not None and bound.best>previous[1]
                t['worst_gap']+=exact[0]-bound.worst;t['best_gap']+=exact[1]-bound.best
                rows.append(dict(task=index,budget=str(budget),depth=depth,
                                 worst=str(bound.worst),best=str(bound.best),
                                 exact_worst=str(exact[0]),exact_best=str(exact[1])))
                previous=bound
    for t in totals.values():
        for k in ('worst_gap','best_gap'):t[k]=str(t[k])
    return dict(tasks=count,seed=seed,depths=list(depths),stationary_maps=maps,
                budget_cases=cases,feasible_policy_checks=feasible_checks,
                totals=totals,rows=rows)


def summarize(records,depths=(0,1,2,3,4),repetitions=3):
    groups=defaultdict(dict)
    for r in records:
        k=r['domain'],r['instance'],r['budget']
        if r['depth'] not in depths or r['repetition'] not in range(repetitions):
            raise ValueError('Unknown depth/repetition')
        pair=r['depth'],r['repetition']
        if pair in groups[k]:raise ValueError('Duplicate study record')
        groups[k][pair]=r
    expected={(d,i) for d in depths for i in range(repetitions)}
    for k,g in groups.items():
        if set(g)!=expected:raise ValueError('Missing depth/repetition')
        complete=[r for r in g.values() if r['complete']]
        if any(frontier(r['points'])!=frontier(complete[0]['points']) or
               frontier(r['vectors'])!=frontier(complete[0]['vectors']) for r in complete):
            raise ValueError(f'Completed fronts or representatives disagree: {k}')
        for r in g.values():
            if complete and any(not any(all(a>=b for a,b in zip(q,p))
                                       for q in frontier(complete[0]['points'])) for p in frontier(r['points'])):
                raise ValueError(f'Partial incumbent contradicts complete front: {k}')
    per_case=[]
    for k,g in sorted(groups.items()):
        item=dict(domain=k[0],instance=k[1],budget=k[2],depths={})
        for d in depths:
            a=[g[d,i] for i in range(repetitions)]
            item['depths'][d]=dict(complete=sum(r['complete'] for r in a),
                statuses=dict(Counter(r['status'] for r in a)),
                median_search_seconds=median(r['search_seconds'] for r in a if r['search_seconds'] is not None) if any(r['search_seconds'] is not None for r in a) else None,
                median_expansions=median(r['expansions'] for r in a if r['expansions'] is not None) if any(r['expansions'] is not None for r in a) else None,
                median_bound_seconds=median(r['bound_seconds'] for r in a if r['bound_seconds'] is not None) if any(r['bound_seconds'] is not None for r in a) else None,
                policy_counts=[len(r['points']) for r in a],
                points=[r['points'] for r in a],
                median_wall_seconds=median(r['wall_seconds'] for r in a),
                peak_rss_kb=max(r['peak_rss_kb'] for r in a))
        per_case.append(item)
    return dict(jobs=len(records),queries=len(groups),depths=list(depths),repetitions=repetitions,
                by_depth={d:dict(complete=sum(r['complete'] for r in records if r['depth']==d),
                                statuses=dict(Counter(r['status'] for r in records if r['depth']==d))) for d in depths},
                cases=per_case)
