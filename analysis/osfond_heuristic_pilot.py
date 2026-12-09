"""Validate complete fronts and feasible partial incumbents across heuristics."""
from collections import Counter
from itertools import combinations
from analysis.osfond_matched import frontier
from campaigns.osfond_heuristic_pilot.campaign import HEURISTICS


def summarize(records, *, heuristics=HEURISTICS):
    grouped = {}
    for row in records:
        key = row['domain'],row['instance'],row['budget']
        bucket = grouped.setdefault(key,{})
        if row['heuristic'] not in heuristics or row['heuristic'] in bucket:
            raise ValueError('Unknown or duplicate heuristic')
        bucket[row['heuristic']] = row
    comparisons = []
    for key,rows in sorted(grouped.items()):
        if set(rows) != set(heuristics):
            raise ValueError('Every query requires all configured heuristics')
        for left,right in combinations(rows.values(),2):
            if left['search_complete'] and right['search_complete']:
                if frontier(left['points']) != frontier(right['points']):
                    raise ValueError(f'Completed heuristic fronts disagree: {key}')
                if frontier(left['vectors']) != frontier(right['vectors']):
                    raise ValueError(f'Completed representative costs disagree: {key}')
            for complete,other in ((left,right),(right,left)):
                if complete['search_complete']:
                    if any(not any(all(qi>=pi for qi,pi in zip(q,p)) for q in frontier(complete['points']))
                           for p in frontier(other['points'])):
                        raise ValueError(f'Incumbent contradicts completed heuristic front: {key}')
        comparisons.append(dict(domain=key[0],instance=key[1],budget=key[2],
            level=next(iter(rows.values()))['level'],normalization=next(iter(rows.values()))['normalization'],
            complete={h:rows[h]['search_complete'] for h in heuristics},
            points={h:rows[h]['points'] for h in heuristics}))
    by_heuristic = {}
    for h in heuristics:
        rows = [r for r in records if r['heuristic']==h]
        by_heuristic[h] = dict(jobs=len(rows),complete=sum(r['search_complete'] for r in rows),
            statuses=dict(Counter(r['status'] for r in rows)),
            search_policies=sum(len(r['points']) for r in rows),
            incomplete_with_search_policies=sum(not r['search_complete'] and bool(r['points']) for r in rows),
            stopping_checkpoints=sum(r['stop_policy_replayed'] for r in rows))
    return dict(jobs=len(records),queries=len(comparisons),by_heuristic=by_heuristic,
        all_complete=sum(all(c['complete'].values()) for c in comparisons)),comparisons


def export(run,output, *, expected_campaign=None, heuristics=HEURISTICS):
    import csv,hashlib,json
    from experiment_support.execution import atomic_json
    from campaigns.osfond_heuristic_pilot.campaign import CAMPAIGN,VERSION
    data = json.loads((run/'report.json').read_text())
    if (data.get('campaign'),data.get('version')) != (expected_campaign or (CAMPAIGN,VERSION)):
        raise ValueError('Wrong heuristic campaign/version')
    if json.loads((run/'status.json').read_text())['state'] != 'finished':
        raise ValueError('Execution not finished')
    summary,comparisons = summarize(data['records'],heuristics=heuristics)
    if output.exists():raise ValueError('Choose a fresh analysis directory')
    output.mkdir(parents=True)
    atomic_json(output/'summary.json',dict(summary=summary,run=str(run.resolve()),report_sha256=hashlib.sha256((run/'report.json').read_bytes()).hexdigest()))
    atomic_json(output/'comparisons.json',comparisons)
    fields = ['domain','instance','budget','level','normalization','heuristic','status','search_complete',
        'statistics_scope','points','vectors','initial_utility','maximum_utility','wall_seconds','peak_rss_kb',
        'preprocessing_seconds','search_seconds','search_excluding_checkpoint_seconds','checkpoint_seconds',
        'first_search_policy_wall_seconds','expansions','generations','heuristic_cache','lookahead_depth','lookahead_configuration']
    with (output/'queries.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in sorted(data['records'],key=lambda r:(r['domain'],r['instance'],r['budget'],r['heuristic'])):
            record={k:row[k] for k in fields if k in row}
            for k in ('points','vectors','heuristic_cache','lookahead_configuration'):record[k]=json.dumps(record.get(k))
            timing=row.get('timings') or {};final=timing if row['statistics_scope']=='final-search-result' else {}
            record.update(wall_seconds=row['execution']['wall_seconds'],peak_rss_kb=row['execution']['peak_child_rss_kb'],
                preprocessing_seconds=timing.get('parsing_compilation_grounding_seconds'),
                search_seconds=final.get('search_including_heuristic_seconds'),
                search_excluding_checkpoint_seconds=final.get('search_excluding_checkpoint_seconds'))
            record.update({k:(row.get('counters') or {}).get(k) for k in ('expansions','generations')})
            writer.writerow(record)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    import argparse
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();export(args.run,args.output)
