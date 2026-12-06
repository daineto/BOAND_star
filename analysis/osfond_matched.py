"""Pair exact fronts and compare feasible incumbents without assuming coverage."""
from collections import Counter
from fractions import Fraction

ALGORITHM_VERSIONS = {'joint':'joint-frontier-v1','repeated':'repeated-constrained-v1'}


def frontier(points):
    return sorted({tuple(Fraction(v) for v in point) for point in points})


def summarize(records):
    by_algorithm = {}
    grouped = {}
    for row in records:
        grouped.setdefault((row['domain'],row['instance'],row['budget']),{})[row['algorithm']] = row
    for algorithm in ALGORITHM_VERSIONS:
        rows = [r for r in records if r['algorithm'] == algorithm]
        by_algorithm[algorithm] = dict(jobs=len(rows),statuses=dict(Counter(r['status'] for r in rows)),
            complete=sum(r['search_complete'] for r in rows),
            incomplete_with_search_policies=sum(not r['search_complete'] and bool(r['points']) for r in rows),
            stopping_checkpoints=sum(r['stop_policy_replayed'] for r in rows),
            search_policies=sum(len(r['points']) for r in rows))
    pairs = []
    for key, algorithms in sorted(grouped.items()):
        if set(algorithms) != set(ALGORITHM_VERSIONS):
            raise ValueError('Matched report requires both algorithms for every budget')
        joint,repeated = algorithms['joint'],algorithms['repeated']
        both = joint['search_complete'] and repeated['search_complete']
        equal = frontier(joint['points']) == frontier(repeated['points']) if both else None
        if both and not equal:
            raise ValueError(f'Completed joint/repeated fronts disagree: {key}')
        if both and frontier(joint['vectors']) != frontier(repeated['vectors']):
            raise ValueError(f'Completed representative costs disagree: {key}')
        # A complete frontier must dominate every independently feasible point
        # reported by an incomplete search on the same query.
        for complete,other in ((joint,repeated),(repeated,joint)):
            if complete['search_complete']:
                for p in frontier(other['points']):
                    if not any(all(qi >= pi for qi,pi in zip(q,p)) for q in frontier(complete['points'])):
                        raise ValueError(f'Feasible incumbent contradicts completed frontier: {key}')
        pairs.append(dict(domain=key[0],instance=key[1],budget=key[2],
                          level=joint['level'],normalization=joint['normalization'],
                          joint_complete=joint['search_complete'],repeated_complete=repeated['search_complete'],
                          both_complete=both,equal_fronts=equal,
                          joint_points=joint['points'],repeated_points=repeated['points']))
    summary = dict(jobs=len(records),pairs=len(pairs),by_algorithm=by_algorithm,
        both_complete=sum(p['both_complete'] for p in pairs),
        joint_only_complete=sum(p['joint_complete'] and not p['repeated_complete'] for p in pairs),
        repeated_only_complete=sum(p['repeated_complete'] and not p['joint_complete'] for p in pairs),
        neither_complete=sum(not p['joint_complete'] and not p['repeated_complete'] for p in pairs))
    return summary,pairs


def validate_record(result,algorithm,budget,heuristic='katz-keyder-hmax-v1'):
    if not result.get('answers'):
        if result.get('complete'):
            raise ValueError('A complete OS query must contain its feasible stop policy')
        return
    if result.get('algorithm') != ALGORITHM_VERSIONS[algorithm] or result.get('budget') != str(budget):
        raise ValueError('Algorithm/budget provenance mismatch')
    if result.get('heuristic') != heuristic:
        raise ValueError('Heuristic provenance mismatch')
    for answer in result['answers']:
        if not answer.get('replayed') or Fraction(answer['c_max']) > budget:
            raise ValueError('Invalid or over-budget policy checkpoint')
    if algorithm == 'repeated':
        rounds = result.get('rounds',[])
        certified = [r for r in rounds if r['status'] == 'optimal' and r['complete']]
        if len(certified) != len(result['answers']):
            raise ValueError('Repeated checkpoints require certified scalar solutions')
        previous = None
        for answer,record in zip(result['answers'],certified):
            if record['loss_min_lt'] != previous:
                raise ValueError('Repeated threshold trace changed')
            if previous is not None and Fraction(answer['loss_min']) >= Fraction(previous):
                raise ValueError('Repeated best-loss threshold is not strictly improving')
            vector = [answer[k] for k in ('c_min','c_max','loss_max','loss_min')]
            if record['vector'] != vector:
                raise ValueError('Repeated scalar certificate disagrees with exported policy')
            previous = answer['loss_min']
        if result.get('complete') and (not rounds or rounds[-1]['status'] != 'infeasible'
                                      or not rounds[-1]['complete']):
            raise ValueError('Repeated coverage lacks its final infeasibility proof')


def export(run,output):
    import csv
    import hashlib
    import json
    from experiment_support.execution import atomic_json
    data = json.loads((run/'report.json').read_text())
    if data.get('campaign') != 'osfond_matched_pilot' or data.get('version') != '1':
        raise ValueError('Wrong matched campaign/version')
    if json.loads((run/'status.json').read_text())['state'] != 'finished':
        raise ValueError('Matched execution is not finished')
    summary,pairs = summarize(data['records'])
    if output.exists():
        raise ValueError('Choose a fresh analysis directory')
    output.mkdir(parents=True)
    atomic_json(output/'summary.json',dict(summary=summary,run=str(run.resolve()),
        report_sha256=hashlib.sha256((run/'report.json').read_bytes()).hexdigest()))
    atomic_json(output/'pairs.json',pairs)
    fields = ['domain','instance','algorithm','budget','level','normalization','status',
              'search_complete','statistics_scope','points','initial_utility','maximum_utility',
              'preprocessing_seconds','search_seconds','search_excluding_checkpoint_seconds',
              'checkpoint_seconds','first_search_policy_wall_seconds','wall_seconds',
              'peak_child_rss_kb','expansions','generations','scalar_calls']
    with (output/'queries.csv').open('w') as stream:
        writer = csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for row in sorted(data['records'],key=lambda r:(r['domain'],r['instance'],r['budget'],r['algorithm'])):
            record = {k:row[k] for k in fields if k in row}
            record['points'] = json.dumps(record['points'])
            timing = row.get('timings') or {}
            final_timing = timing if row['statistics_scope'] == 'final-search-result' else {}
            record.update(preprocessing_seconds=timing.get('parsing_compilation_grounding_seconds'),
                search_seconds=final_timing.get('search_including_heuristic_seconds'),
                search_excluding_checkpoint_seconds=final_timing.get('search_excluding_checkpoint_seconds'),
                wall_seconds=row['execution']['wall_seconds'],peak_child_rss_kb=row['execution']['peak_child_rss_kb'])
            record.update({k:(row.get('counters') or {}).get(k) for k in ('expansions','generations','scalar_calls')})
            writer.writerow(record)
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path);parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args();export(args.run,args.output)
