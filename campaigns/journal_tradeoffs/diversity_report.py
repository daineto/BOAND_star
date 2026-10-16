"""Report finished fixed-suite measurements without selecting or dropping cases."""
import argparse
import json
from pathlib import Path


def report(directory):
    status=json.loads((directory/'status.json').read_text())
    if status['state']!='finished':raise ValueError('Execution must finish first')
    manifest=json.loads((directory/'manifest.json').read_text())
    rows=json.loads((directory/'measurements.json').read_text())
    entries={e['identity']:e for e in manifest['entries']}
    lines=['# FrozenLake diversity suite — definition 2', '',
           f'Fixed revision `{manifest["revision"]}`. Raw run: `{directory}`.', '',
           'One run per planner/input; 600 seconds/invocation, 6,000,000 KB/job, four workers. '
           'No selected instance is dropped after execution.', '',
           '| Planner | Attempted | Completed searches | Solvable inputs with proper exports | Unsolvability proofs | Memory failures |',
           '|---|---:|---:|---:|---:|---:|']
    for config in manifest['configurations']:
        selected=[r for r in rows if r['configuration']==config]
        proper=sum(bool(entries[r['instance']]['expected_front']) and r['validation']['status']=='valid' for r in selected)
        complete=sum(r.get('complete',False) for r in selected)
        unsolvable=sum(r.get('complete',False) and not entries[r['instance']]['expected_front'] for r in selected)
        memory=sum(r['termination']=='memory_error' for r in selected)
        lines.append(f'| {config} | {len(selected)} | {complete if config!="PRP" else "n/a"} | {proper} | {unsolvable if config!="PRP" else "n/a"} | {memory} |')
    lines += ['', '## Per-instance measurements', '',
              '| Instance | Planner | Status | First proper marker, total s | Completion search s | Expansions | Generations | Peak child RSS MiB | Costs |',
              '|---|---|---|---:|---:|---:|---:|---:|---|']
    for identity in entries:
        for r in (r for r in rows if r['instance']==identity):
            config,e,v=r['configuration'],r['execution'],r['validation']
            complete=r.get('complete',False)
            state='unsolvable' if complete and not entries[identity]['expected_front'] else 'complete' if complete else 'proper export' if v['status']=='valid' else r['termination'] if r['resource_failure'] else v['status']
            marker=e['first_strong_cyclic_certification_wall_seconds'] if config=='PRP' else e['boand_first_proper_policy_wall_seconds']
            first=f'{marker:.3f}' if marker is not None and v['status']=='valid' else '—'
            stats=r.get('stats',[])
            last=stats[-1] if complete else None
            search=f'{last["time"]:.3f}' if last else '—'
            costs='; '.join(f'({b},{"∞" if w==999999 else w})' for b,w in r.get('costs',[])) or '—'
            lines.append(f'| {identity} | {config} | {state} | {first} | {search} | {last["expansions"] if last else "—"} | {last["generations"] if last else "—"} | {e["peak_child_rss_kb"]/1024:.1f} | {costs} |')
    prp=[r for r in rows if r['configuration']=='PRP' and r['validation']['status']=='valid']
    lines+=['','## PRP quality','',f'{len(prp)} proper exports; {sum(r.get("dominated",False) for r in prp)} dominated by reference fronts. '
            'Reference fronts remain valid for known-solvable resource-limited cases; they are not claimed as completed BOAND runs.', '',
            'Infinity denotes an unbounded worst cost, never a finite quality ratio. PRP is satisficing, '
            'and a proper export is not a front-completion or unsolvability proof. First-policy coverage '
            'excludes unsolvable inputs and counts only independently replayed proper exports. '
            'PRP marker times refer to internal strong-cyclic certification, while only its final export '
            'is replayed; the earlier policy snapshot is not independently validated. BOAND marker '
            'times refer to first proper-policy acceptance. Both markers include invocation startup. '
            'Completion search times exclude preprocessing. Peak child RSS is not aggregate process-tree '
            'memory. Single concurrent measurements are not repeated speedup comparisons.','']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();text=report(args.directory)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)


if __name__=='__main__':main()
