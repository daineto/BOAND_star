"""Calibration summaries; incomplete fronts are feasible evidence only."""
from collections import Counter
from fractions import Fraction


def summarize(records):
    summary = dict(jobs=len(records), statuses=dict(Counter(r['status'] for r in records)),
                   by_profile={})
    for profile in ('primary', 'sensitivity'):
        rows = [r for r in records if r['profile'] == profile]
        summary['by_profile'][profile] = dict(jobs=len(rows), statuses=dict(Counter(r['status'] for r in rows)))
    completed = [r for r in records if r['status'] == 'complete']
    summary['completed_properties'] = dict(
        single_point=sum(len(r['points']) == 1 for r in completed),
        multiple_points=sum(len(r['points']) > 1 for r in completed),
        guaranteed_improvement=sum(any(Fraction(p[0]) > Fraction(r['initial_utility']) for p in r['points'])
                                   for r in completed),
        possible_improvement=sum(any(Fraction(p[1]) > Fraction(r['initial_utility']) for p in r['points'])
                                 for r in completed),
        reaches_additive_upper_bound=sum(any(Fraction(p[0]) == Fraction(r['maximum_utility'])
                                            for p in r['points']) for r in completed))
    # Budget monotonicity applies to certified optima, not timeout incumbents.
    groups = {}
    for r in completed:
        groups.setdefault((r['domain'], r['instance'], r['seed']), []).append(r)
    checks = 0
    for rows in groups.values():
        rows.sort(key=lambda r:r['budget'])
        for lower,upper in zip(rows, rows[1:]):
            for i in (0, 1):
                if max(Fraction(p[i]) for p in lower['points']) > max(Fraction(p[i]) for p in upper['points']):
                    raise ValueError('Certified utility decreased when budget increased')
            checks += 1
    summary['completed_budget_monotonicity_pairs'] = checks
    return summary


def export(run, output):
    import csv
    import hashlib
    import json
    from experiment_support.execution import atomic_json
    data = json.loads((run/'report.json').read_text())
    if data.get('campaign') != 'osfond_construction_pilot' or data.get('version') != '1':
        raise ValueError('Wrong construction campaign/version')
    if json.loads((run/'status.json').read_text())['state'] != 'finished':
        raise ValueError('Construction execution is not finished')
    if output.exists():
        raise ValueError('Choose a fresh analysis directory')
    output.mkdir(parents=True)
    atomic_json(output/'summary.json', dict(summary=summarize(data['records']),
        run=str(run.resolve()),report_sha256=hashlib.sha256((run/'report.json').read_bytes()).hexdigest()))
    fields = ['domain','instance','seed','profile','normalization','budget','labels','status',
              'initial_utility','maximum_utility','points','goal_counts','stop_policy_replayed',
              'search_seconds','preprocessing_seconds','peak_child_rss_kb','expansions','generations']
    with (output/'queries.csv').open('w') as stream:
        writer = csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        for row in sorted(data['records'],key=lambda r:(r['domain'],r['instance'],r['seed'],r['budget'])):
            record = {k:row[k] for k in fields if k in row}
            for k in ('labels','points','goal_counts'):
                record[k] = json.dumps(record[k])
            timing = row.get('timings') or {}
            record.update(search_seconds=timing.get('search_including_heuristic_seconds'),
                          preprocessing_seconds=timing.get('parsing_compilation_grounding_seconds'),
                          peak_child_rss_kb=row['execution'].get('peak_child_rss_kb'))
            record.update({k:(row.get('counters') or {}).get(k) for k in ('expansions','generations')})
            writer.writerow(record)
    primary = {(r['domain'],r['instance'],r['budget']):r for r in data['records'] if r['seed'] == 0}
    comparisons = []
    for row in [r for r in data['records'] if r['seed'] == 1] + data['identical_assignment_reuse']:
        base = primary[row['domain'],row['instance'],row['budget']]
        identical = 'status' not in row
        other = base if identical else row
        comparisons.append(dict(domain=row['domain'],instance=row['instance'],budget=row['budget'],
                                identical_assignment=identical,primary_status=base['status'],
                                sensitivity_status=other['status'],
                                primary_points=base['points'],sensitivity_points=other['points'],
                                both_complete=base['status'] == other['status'] == 'complete'))
    atomic_json(output/'sensitivity.json', comparisons)
    print(json.dumps(summarize(data['records']),indent=2))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    export(args.run,args.output)
