"""Summarize repeated timing probes, retaining coverage failures explicitly."""
import json
import math
from pathlib import Path
import statistics as st
import sys
from campaigns.journal_prp_comparison.analysis import relation


def summarize(directory):
    directory=Path(directory).resolve()
    if json.loads((directory/'status.json').read_text())['state']!='finished':raise ValueError('Incomplete study')
    rows=json.loads((directory/'measurements.json').read_text())
    groups={}
    for r in rows:groups.setdefault((r['instance'],r['planner']),[]).append(r)
    keys=list(dict.fromkeys(r['instance'] for r in rows))
    table=[];ratios=[];search_ratios=[]
    def median(records,field):
        vals=[r['execution'][field] for r in records]
        return st.median(vals) if all(v is not None for v in vals) else None
    for key in keys:
        b=groups[key,'BOAND'];p=groups[key,'PRP']
        if len(b)!=3 or len(p)!=3:raise ValueError('Expected three repetitions')
        proper=sum(r['validation']['status']=='valid' for r in p)
        bf=median(b,'boand_first_proper_policy_wall_seconds');pc=median(p,'first_strong_cyclic_certification_wall_seconds') if proper==3 else None
        bs=st.median(r['stats'][0]['time'] for r in b) if bf else None
        ps=median(p,'first_strong_cyclic_certification_search_seconds') if proper==3 else None
        if bf and pc:ratios.append(bf/pc)
        if bs and ps:search_ratios.append(bs/ps)
        costsets={tuple((r['validation']['best'],r['validation']['worst'])) for r in p if r['validation']['status']=='valid'}
        table.append({'instance':key,'prp_valid_repetitions':proper,'boand_first_wall':bf,'prp_certification_wall':pc,
                      'boand_first_search':bs,'prp_certification_search':ps,
                      'prp_final_construction_search':median(p,'first_policy_search_seconds') if proper==3 else None,
                      'boand_invocation':median(b,'wall_seconds'),'prp_invocation':median(p,'wall_seconds'),
                      'boand_complete_search':st.median(r['stats'][-1]['time'] for r in b),
                      'boand_first_wall_range':[min(r['execution']['boand_first_proper_policy_wall_seconds'] for r in b),max(r['execution']['boand_first_proper_policy_wall_seconds'] for r in b)] if bf else None,
                      'prp_certification_wall_range':[min(r['execution']['first_strong_cyclic_certification_wall_seconds'] for r in p),max(r['execution']['first_strong_cyclic_certification_wall_seconds'] for r in p)] if pc else None,
                      'prp_costs':sorted(costsets),'boand_front':b[0]['costs'],
                      'quality':[relation(list(c),b[0]['costs']) for c in sorted(costsets)],
                      'prp_validation':[r['validation'] for r in p]})
    data={'rows':table,'matched_first_wall_boand_over_prp_geomean':math.exp(st.mean(map(math.log,ratios))),
          'search_boand_over_prp_geomean':math.exp(st.mean(map(math.log,search_ratios))), 'matched_cases':len(ratios)}
    data['coverage']={'boand_solvable':10,'boand_solved_each_repetition':sum(bool(r['boand_first_wall']) for r in table),
                      'prp_solved_all_repetitions':sum(r['prp_valid_repetitions']==3 for r in table)}
    differences=[100*(r['prp_final_construction_search']/r['prp_certification_search']-1) for r in table if r['prp_certification_search']]
    data['final_construction_over_certification_percent_range']=[min(differences),max(differences)]
    (directory/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
    def fmt(v):return '—' if v is None else f'{v:.4f}'
    lines=['# PRP and BOAND* performance-suite timing probe','',
           'Three repetitions of the fixed 11-domain journal performance selection; one active planner at a time, seed 0, 30 seconds per invocation and 6,000,000 KB virtual memory. Planner order alternates by repetition. BOAND* uses direct FD/hmax; PRP uses the established configuration with its repair budget reduced to the common 30-second invocation cap. This is a separate timing probe, not a revision of either frozen campaign. Independent replay runs afterward under the same bounds.','',
           '| Instance | PRP proper exports | BOAND first wall s | PRP certification wall s | BOAND first search s | PRP certification search s | PRP final construction search s |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for r in table:lines.append('| '+r['instance']+' | '+str(r['prp_valid_repetitions'])+'/3 | '+' | '.join(fmt(r[f]) for f in ['boand_first_wall','prp_certification_wall','boand_first_search','prp_certification_search','prp_final_construction_search'])+' |')
    lines+=['',f'Coverage in every repetition: BOAND* {data["coverage"]["boand_solved_each_repetition"]}/10 solvable instances, PRP {data["coverage"]["prp_solved_all_repetitions"]}/10. The unsolvable blocksworld case contributes zero first-policy coverage. Its PRP export is incomplete (reachable nongoal without an action); PRP tireworld-truck reaches the 30-second timeout without an export. These do not establish PRP unsolvability.','',
            'All values are medians. Wall time starts immediately before launching the planner invocation and includes startup and preprocessing. BOAND* emits an opt-in flushed message at acceptance of its first proper policy; its search statistic is the original internal timer. PRP timestamps the first existing “Marking policy strong cyclic.” message, before subsequent scoring/final evaluation. Search time for PRP starts at the wrapper’s search-launch message and includes binary startup/task loading. This boundary is broader than BOAND*’s search-loop timer.','',
            'PRP certification is an internal claim: we independently replay the final export, not a saved snapshot at the first certification. Accordingly, the certification times are provisional first-policy measurements. Missing certification is left unavailable; final construction is never silently substituted. Wrapper receipt timestamps can include output-delivery delays.','',
            f'Among {len(ratios)} matched successful cases, the geometric mean BOAND*/PRP ratio is {data["matched_first_wall_boand_over_prp_geomean"]:.2f} for first-policy wall time and {data["search_boand_over_prp_geomean"]:.2f} for the differently bounded search intervals. A ratio above one means PRP is faster. Coverage failures and the unsolvable instance are excluded from these ratios. These are comparisons of each planner’s returned policy, without equal quality/optimality guarantees.','',
            '| Instance | BOAND complete invocation s | PRP complete invocation s | PRP cost pairs | Relation to BOAND complete front |',
            '|---|---:|---:|---|---|']
    for r in table:lines.append(f'| {r["instance"]} | {fmt(r["boand_invocation"])} | {fmt(r["prp_invocation"])} | {r["prp_costs"]} | {r["quality"]} |')
    lines+=['',f'Changing PRP’s endpoint from final construction to first certification reduces the reported interval by a small amount here: final-construction medians are {min(differences):.2f}–{max(differences):.2f}% longer than certification medians. Startup/preprocessing boundaries have a much larger effect on the aggregate comparison. Eight PRP policies match a Pareto pair; the first-responders policy has infinite worst cost and is dominated.','',
            'In cost pairs, 999999 is the infinity sentinel. Invocation completion is consistently measured but BOAND* completes its whole Pareto front, whereas PRP completes its satisficing process. It must not be labeled an equal-output speedup.','',
            'Per-repetition execution receipts, commands, stdout, costs, replay outcomes, hashes, native build metadata and min/max first-policy wall ranges are retained in the raw measurements and summary. Repetitions use the same seed to measure runtime variability, not seed sensitivity. Source and PRP executable hashes were checked unchanged at the end. One first-responders PRP invocation took 0.47 s versus 0.054–0.057 s in the other repetitions, largely before search; medians limit that outlier’s influence, but three repetitions provide limited statistical evidence.','',
            'Provenance correction: the original manifest’s descriptive PRP flag list retained the upstream 600-second repair-budget default. All 33 executed PRP request files specify both a 30-second repair budget and a 30-second invocation limit. The original manifest/source snapshot remains intact; `manifest-flags-audit.json` records the correction, and the runner was corrected after execution.','',
            f'Raw evidence: `{directory.relative_to(Path(__file__).resolve().parents[1])}`. Reproduce with `PYTHONHASHSEED=0 .venv/bin/python -m analysis.prp_performance_timing`, then `.venv/bin/python -m analysis.prp_performance_timing_report RUN_DIRECTORY`.']
    (directory/'report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(data,indent=2))

if __name__=='__main__':summarize(sys.argv[1])
