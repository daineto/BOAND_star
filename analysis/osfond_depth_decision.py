"""Summarize depth comparisons without treating censored times as completions."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from fractions import Fraction
import json
from pathlib import Path
from statistics import median


def area(points,initial,maximum):
    """Normalized dominated-area gain over stop, with the origin as reference."""
    low,high=Fraction(initial),Fraction(maximum)
    if high==low:return 1.0
    points=[(Fraction(x),Fraction(y)) for x,y in points]+[(low,low)]
    xs=sorted({Fraction(0),*[x for x,y in points]});value=Fraction(0)
    for left,right in zip(xs,xs[1:]):
        top=max(y for x,y in points if x>=right)
        value+=(right-left)*top
    return float((value-low*low)/(high*high-low*low))


def summarize(records):
    grouped=defaultdict(list)
    for r in records:grouped[r['domain'],r.get('original_instance',r['instance']),r['budget'],r['heuristic']].append(r)
    rows=[]
    for (domain,instance,budget,cfg),items in sorted(grouped.items()):
        final=[r for r in items if r['statistics_scope']=='final-search-result']
        times=[r['timings']['search_including_heuristic_seconds'] for r in final if r['search_complete']]
        counters=[r['counters'] for r in final if r.get('counters')]
        rows.append(dict(domain=domain,instance=instance,budget=budget,configuration=cfg,
            level=items[0]['level'],runs=len(items),complete=sum(r['search_complete'] for r in items),
            statuses=dict(Counter(r['status'] for r in items)),
            median_complete_search_seconds=median(times) if times else None,
            median_peak_rss_kb=median(r['execution']['peak_child_rss_kb'] for r in items),
            final_statistics=len(final),
            median_bound_seconds=median(r['timings']['bound_evaluation_seconds'] for r in final) if final else None,
            median_expansions=median(c['expansions'] for c in counters) if counters else None,
            median_generations=median(c['generations'] for c in counters) if counters else None,
            median_max_open=median(c['max_open'] for c in counters) if counters else None,
            median_normalized_area=median(area(r['points'],r['initial_utility'],r['maximum_utility']) for r in items),
            point_counts=[len(r['points']) for r in items],
            depth_counts=[(r.get('adaptive_statistics') or {}).get('selected_depths') for r in items]))
    configs=sorted({r['configuration'] for r in rows});totals={}
    for cfg in configs:
        group=[r for r in rows if r['configuration']==cfg]
        totals[cfg]=dict(runs=sum(r['runs'] for r in group),complete=sum(r['complete'] for r in group),
            all_repeats_complete=sum(r['complete']==r['runs'] for r in group),
            statuses=dict(sum((Counter(r['statuses']) for r in group),Counter())),
            median_query_normalized_area=median(r['median_normalized_area'] for r in group))
    return dict(analysis_version='2',by_configuration=totals,queries=len({(r['domain'],r['instance'],r['budget']) for r in rows}),rows=rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('run',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();path=args.run/'report.json'
    data=json.loads((path if path.exists() else args.run/'progress.json').read_text())
    result=summarize(data['records'])
    record_path=path if path.exists() else args.run/'progress.json'
    result.update(run=str(args.run.resolve()),record_sha256=hashlib.sha256(record_path.read_bytes()).hexdigest(),
                  analysis_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'depth-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    with (args.output/'depth-queries.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(result['rows'][0]));writer.writeheader()
        for row in result['rows']:writer.writerow({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    print(json.dumps(result['by_configuration'],indent=2))

if __name__=='__main__':main()
