"""Summarize a finished quality calibration without treating timeouts as fronts."""
import argparse
import csv
import json
from pathlib import Path
import hashlib


def summarize(directory):
    if json.loads((directory/'status.json').read_text())['state']!='finished':
        raise ValueError('Calibration must be finished')
    manifest=json.loads((directory/'manifest.json').read_text())
    rows=json.loads((directory/'measurements.json').read_text())
    output=[]
    for entry in manifest['entries']:
        record=next(r for r in rows if r['configuration']=='lmcut' and r['instance']==entry['identity'])
        reference=json.loads((directory/'oracles'/(entry['identity']+'.json')).read_text())
        front=reference['result']['front'] if reference['status']=='exact' else record['costs'] if record['complete'] else None
        if front is not None:
            front=[[b,'infinity' if w==999999 else w] for b,w in front]
        stats=record['stats'][-1] if record['complete'] else None
        output.append(dict(instance=entry['identity'],family=entry['family'],parameters=entry['parameters'],
                           oracle_status=reference['status'],reference_front=reference.get('result',{}).get('front'),
                           complete=record['complete'],termination=record['termination'],
                           known_front=front,front_basis='independent' if reference['status']=='exact' else 'BOAND completed' if record['complete'] else 'unknown',
                           search_seconds=stats['time'] if stats else None,
                           expansions=stats['expansions'] if stats else None,
                           generations=stats['generations'] if stats else None,
                           max_open=stats['max_open'] if stats else None,
                           wall_seconds=record['execution']['wall_seconds'],
                           peak_rss_kb=record['execution']['peak_child_rss_kb'],
                           replay=record['validation']['status'],policies=len(record['costs'])))
    return output,rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    summary,rows=summarize(a.directory)
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    fields=list(summary[0])
    with (a.output/'summary.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in summary:writer.writerow({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,4,figsize=(13,3.8))
    for ax,family in zip(axes,('responders','tires','truck','elevators')):
        group=[r for r in summary if r['family']==family]
        for i,r in enumerate(group):
            if r['known_front'] is None:continue
            pairs=r['known_front'];xs=[v[0] for v in pairs];ys=[v[1] for v in pairs]
            ax.plot(xs,ys,'o-' if r['complete'] else 's--',alpha=.75,label=str(r['parameters']))
        completed=sum(r['complete'] for r in group)
        ax.set_title(f'{family.title()}\n{completed}/{len(group)} completed searches')
        ax.set_xlabel('Best cost');ax.set_ylabel('Worst cost');ax.grid(alpha=.2)
    fig.suptitle('Finite fronts across the parameter calibration',fontsize=13)
    fig.text(.5,.005,'Solid circles: completed BOAND* fronts; dashed squares: exact references with resource-limited BOAND* searches. Coincident fronts overlap.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.045,1,.93));fig.savefig(a.output/'fronts.png',dpi=170);plt.close(fig)
    total=sum(len(r['costs']) for r in rows)
    stats={f:dict(candidates=sum(r['family']==f for r in summary),complete=sum(r['family']==f and r['complete'] for r in summary),
                  known_nonsingleton=sum(r['family']==f and r['known_front'] is not None and len(r['known_front'])>1 for r in summary)) for f in ('responders','tires','truck','elevators')}
    provenance=dict(run=str(a.directory.resolve()),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    measurements_sha256=hashlib.sha256((a.directory/'measurements.json').read_bytes()).hexdigest(),
                    manifest_sha256=hashlib.sha256((a.directory/'manifest.json').read_bytes()).hexdigest(),
                    completed=sum(r['complete'] for r in summary),policies_replayed=total,families=stats)
    (a.output/'analysis.json').write_text(json.dumps(provenance,indent=2)+'\n');print(json.dumps(provenance,indent=2))


if __name__=='__main__':main()
