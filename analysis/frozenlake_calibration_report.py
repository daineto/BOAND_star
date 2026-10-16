"""Summarize a finished version-1 FrozenLake calibration without rerunning planners."""
import argparse
import json
from pathlib import Path


def report(directory):
    status = json.loads((directory/'status.json').read_text())
    if status['state'] != 'finished':
        raise ValueError(f'Calibration is {status["state"]}; final report requires finished execution')
    manifest = json.loads((directory/'manifest.json').read_text())
    rows = json.loads((directory/'measurements.json').read_text())
    lines = ['# Staged FrozenLake calibration', '',
             f'Source revision: `{manifest["revision"]}`. Raw evidence: `{directory}`.', '',
             'One run per case, 600 seconds per invocation, 6,000,000 KB per job, '
             'three configuration workers. These measurements calibrate difficulty; '
             'they do not establish repeatable speedups.', '',
             '| Instance | Planner | Proper export | Completed front | First proper marker, total s | Completion search s | Peak child RSS MiB | Costs |',
             '|---|---|---|---|---:|---:|---:|---|']
    for r in sorted(rows,key=lambda r:(r['instance'],r['configuration'])):
        e, v = r['execution'], r['validation']
        marker = e['first_strong_cyclic_certification_wall_seconds'] if r['configuration']=='PRP' else e['boand_first_proper_policy_wall_seconds']
        marker = f'{marker:.3f}' if marker is not None and v['status']=='valid' else '—'
        complete = r.get('complete',False)
        elapsed = f'{r["stats"][-1]["time"]:.3f}' if complete else '—'
        costs = '; '.join(f'({b},{"∞" if w==999999 else w})' for b,w in r.get('costs',[])) or '—'
        lines.append(f'| {r["instance"]} | {r["configuration"]} | {v["status"]} | '
                     f'{"yes" if complete else "n/a" if r["configuration"]=="PRP" else r["termination"]} | '
                     f'{marker} | {elapsed} | {e["peak_child_rss_kb"]/1024:.1f} | {costs} |')
    lines += ['', '## Coverage and quality', '']
    for c in manifest['configurations']:
        selected = [r for r in rows if r['configuration']==c]
        skips = json.loads((directory/f'{c}-skips.json').read_text())
        proper = sum(r['validation']['status']=='valid' for r in selected)
        complete = sum(r.get('complete',False) for r in selected)
        dominated = sum(r.get('dominated',False) for r in selected)
        lines.append(f'- {c}: {len(selected)} attempted; {proper} proper exports; '
                     f'{complete} complete fronts; {len(skips)} explicitly skipped cases; '
                     f'{dominated} recorded dominated PRP policies.')
    lines += ['', 'BOAND completion requires the exact expected front and replay of every export. '
              'Timeout incumbents count only when replayed. PRP completion is not a Pareto-front proof. '
              'Its first-certification marker is an internal claim: only the final exported policy '
              'is independently replayed. Infinite worst costs are not finite quality ratios. '
              'Peak RSS describes a child process, not combined process-tree memory.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    text = report(args.directory)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(text)


if __name__ == '__main__':
    main()
