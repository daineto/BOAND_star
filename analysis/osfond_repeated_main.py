"""Baseline/preflight exports preserving certified scalar-round evidence."""
from collections import Counter
import csv
import json
from pathlib import Path
from analysis.osfond_matched import summarize as paired_summary
from experiment_support.execution import atomic_json
from experiment_support.osfond_calibration import sha


def summarize(records):
    algorithms={r['algorithm'] for r in records}
    if algorithms=={'joint','repeated'}:return paired_summary(records)
    if algorithms!={'repeated'}:raise ValueError('Unexpected baseline algorithms')
    keys=[(r['domain'],r['instance'],r['budget']) for r in records]
    if len(set(keys))!=len(keys):raise ValueError('Duplicate baseline query')
    return dict(jobs=len(records),queries=len(records),by_algorithm={'repeated':dict(
        jobs=len(records),complete=sum(r['search_complete'] for r in records),
        statuses=dict(Counter(r['status'] for r in records)),
        stopping_checkpoints=sum(r['stop_policy_replayed'] for r in records),
        search_policies=sum(len(r['points']) for r in records))}),[]


def export(run,output):
    manifest=json.loads((run/'manifest.json').read_text());data=json.loads((run/'report.json').read_text())
    if data['campaign']!='osfond_repeated_main' or data['version'] not in ('1','2') or manifest.get('version',data['version'])!=data['version'] or json.loads((run/'status.json').read_text())['state']!='finished':raise ValueError('Require a finished baseline run')
    keys=lambda rows:sorted((r['domain'],r['instance'],r['budget'],r['algorithm']) for r in rows)
    if keys(manifest['jobs'])!=keys(data['records']):raise ValueError('Report inventory differs from manifest')
    summary,pairs=summarize(data['records'])
    if output.exists():raise ValueError('Choose a fresh analysis directory')
    output.mkdir(parents=True)
    atomic_json(output/'summary.json',dict(summary=summary,run=str(run.resolve()),report_sha256=sha(run/'report.json')))
    atomic_json(output/'comparisons.json',pairs)
    atomic_json(output/'validation.json',dict(jobs=len(data['records']),initial_replays=sum(r['stop_policy_replayed'] for r in data['records']),
        jobs_without_initial_replay=[{k:r[k] for k in ('domain','instance','budget','algorithm','status')} for r in data['records'] if not r['stop_policy_replayed']]))
    fields=('domain','instance','budget','level','algorithm','heuristic','status','search_complete','statistics_scope',
            'lookahead_depth','lookahead_configuration','heuristic_cache','points','vectors','rounds','wall_seconds','peak_rss_kb','preprocessing_seconds','search_seconds','bound_seconds','expansions','generations')
    with (output/'queries.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for r in sorted(data['records'],key=lambda x:(x['domain'],x['instance'],x['budget'],x['algorithm'])):
            record={k:r[k] for k in fields if k in r};timing=r.get('timings') or {};counters=r.get('counters') or {}
            for k in ('points','vectors','rounds','lookahead_configuration','heuristic_cache'):record[k]=json.dumps(r.get(k))
            record.update(wall_seconds=r['execution']['wall_seconds'],peak_rss_kb=r['execution']['peak_child_rss_kb'],
                preprocessing_seconds=timing.get('parsing_compilation_grounding_seconds'),
                search_seconds=timing.get('search_including_heuristic_seconds') if r['statistics_scope']=='final-search-result' else None,
                bound_seconds=timing.get('bound_evaluation_seconds') if r['statistics_scope']=='final-search-result' else None,
                expansions=counters.get('expansions'),generations=counters.get('generations'))
            writer.writerow(record)
    return summary


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(export(a.run,a.output),indent=2))
