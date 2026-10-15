"""Report the local composition certificate and bounded native follow-up."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle,Patch
import numpy as np

ROOT=Path(__file__).resolve().parents[2]


def draw(ax,record,title):
    core={(x+a,y+b) for (x,y),w in zip(record['room_origins'],record['room_widths'])
          for a in range(w) for b in range(4)}
    matrix=np.zeros((record['height'],record['width']))
    for x,y,kind in record['cells']:
        if kind=='ice':matrix[y,x]=1 if (x,y) in core else 2
    ax.imshow(matrix,origin='lower',cmap=ListedColormap(['#cbd2d9','#ffffff','#a8d1f0']),vmin=0,vmax=2)
    for (x,y),width,kind in zip(record['room_origins'],record['room_widths'],record['room_types']):
        ax.add_patch(Rectangle((x-.5,y-.5),width,4,fill=False,ec='#3b5368',lw=1.4))
        if len(record['room_types'])>1:ax.text(x+(width-1)/2,y+3.6,kind,ha='center')
    for point,text,color in ((record['start'],'S','#20704c'),(record['goal'],'G','#9b3444')):
        ax.text(*point,text,ha='center',va='center',weight='bold',color=color,fontsize=11)
    ax.set_xticks([]);ax.set_yticks([])
    ax.set_xticks(np.arange(-.5,record['width'],1),minor=True)
    ax.set_yticks(np.arange(-.5,record['height'],1),minor=True)
    ax.grid(which='minor',color='#8999a7',lw=.4,alpha=.7)
    ax.tick_params(which='both',bottom=False,left=False)
    ax.set_title(title,pad=12,fontsize=12)


def generate(analysis_root,output):
    output.mkdir(parents=True,exist_ok=True)
    state=json.loads((analysis_root/'status.json').read_text())
    if state['phase']!='finished':raise ValueError('Execution and replay must finish first')
    records=json.loads((ROOT/'benchmarks/journal_tradeoffs/open_followup/generation.json').read_text())['instances']
    definitions={r['instance']:r for r in records}
    rows,provenance=[],[];policy_count=0;planner=None
    for profile in ('smoke','wider','mixed','four'):
        file=analysis_root/(profile+'-analysis')/'report.json';report=json.loads(file.read_text())
        validation=json.loads(file.with_name('validation.json').read_text())
        if report['issues'] or report['errors']:raise ValueError('Incomplete reference validation')
        run=Path(state[profile+'_directory']);manifest=json.loads((run/'manifest.json').read_text())
        if planner is None:planner=manifest['planner_files']
        if planner!=manifest['planner_files']:raise ValueError('Planner changed during follow-up')
        if (manifest['timeout_seconds'],manifest['memory_kb'],manifest['parallel_runs'],manifest['pythonhashseed'])!=(600,6000000,4,'0'):
            raise ValueError('Unexpected resource settings')
        provenance.append({'run':str(run.relative_to(ROOT)),
                           'manifest_sha256':hashlib.sha256((run/'manifest.json').read_bytes()).hexdigest(),
                           'analysis_sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
        for row in report['rows']:
            check=validation['/'.join([row['configuration'],'frozenlake',row['instance']])]
            if not row['completed'] or row['front']!=definitions[row['instance']]['front'] or check['status']!='valid':
                raise ValueError('Search, cost or replay gate failed')
            if len(check['policies'])!=len(row['front']):raise ValueError('Unexpected emitted policy count')
            policy_count+=len(check['policies']);rows.append(row)
    if len(rows)!=8 or policy_count!=24:raise ValueError('Unexpected bounded selection')
    certificate=json.loads((analysis_root/'base-certificate.json').read_text())
    if (certificate['assignments']!=1179648 or certificate['finite_cost_pairs']!=[[5,16],[6,12],[6,14]]
            or certificate['front']!=[[5,16],[6,12]] or certificate['minimum_any_path']!=5):
        raise ValueError('Local composition certificate differs')
    base=ROOT/'benchmarks/journal_tradeoffs/open_rooms'
    if certificate['domain_sha256']!=hashlib.sha256((base/'domain.pddl').read_bytes()).hexdigest() or certificate['problem_sha256']!=hashlib.sha256((base/'open-rooms-k01-p3.pddl').read_bytes()).hexdigest():
        raise ValueError('Certificate refers to different local PDDL')
    samples=list(csv.DictReader((analysis_root/'resources.csv').open()))
    resources={'samples':len(samples),'minimum_available_gib':min(int(s['available_kb']) for s in samples)/1024**2,
               'maximum_combined_planner_rss_mib':max(int(s['planner_rss_kb']) for s in samples)/1024,
               'maximum_active_planners':max(int(s['planner_jobs']) for s in samples)}
    (output/'report-data.json').write_text(json.dumps({'rows':rows,'policy_count':policy_count,
        'certificate':certificate,'resources':resources,'provenance':provenance},indent=2)+'\n')

    A,B,AB=definitions['open-followup-A'],definitions['open-followup-B'],definitions['open-followup-AB']
    fig=plt.figure(figsize=(12,7))
    layout=fig.add_gridspec(2,2,height_ratios=(1.2,1),hspace=.4)
    draw(fig.add_subplot(layout[0,0]),A,'A: open 3×4 room\n(5,16), (6,12)')
    draw(fig.add_subplot(layout[0,1]),B,'B: open 5×4 room\n(6,19), (7,14)')
    draw(fig.add_subplot(layout[1,:]),AB,'Heterogeneous pair: start in A at right, then enter B at left')
    fig.legend(handles=[Patch(fc='#ffffff',ec='#8999a7',label='Room ice'),Patch(fc='#a8d1f0',label='Exterior corridor ice'),Patch(fc='#cbd2d9',label='Wall')],
               loc='lower center',ncol=3,frameon=False)
    fig.subplots_adjust(bottom=.1,top=.9)
    fig.savefig(output/'heterogeneous-maps.png',dpi=180,bbox_inches='tight');plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11.5,4.5))
    for k in (1,2,3,4):
        front=[(11*k-6+j,27*k-11-4*j) for j in range(k+1)]
        axes[0].plot(*zip(*front),'o-',label=f'{k} A room(s): {k+1} points')
    axes[0].set(title='Identical-room fronts, checked through four',xlabel='Best-case cost',ylabel='Worst-case cost')
    axes[0].legend(fontsize=9);axes[0].grid(alpha=.25)
    front=AB['front'];axes[1].plot(*zip(*front),'o-',color='#2468a0',label='A+B Pareto front')
    axes[1].scatter([18],[42],marker='x',s=85,color='#a74e3a',label='Dominated mixed choice',zorder=4)
    axes[1].annotate('(18,42)',(18,42),xytext=(-70,15),textcoords='offset points',fontsize=10,
                     arrowprops=dict(arrowstyle='-',color='#a74e3a'))
    axes[1].annotate('(18,41)',(18,41),xytext=(20,-5),textcoords='offset points',fontsize=10)
    axes[1].set(title='Different rooms still yield only three points',xlabel='Best-case cost',ylabel='Worst-case cost')
    axes[1].set_xticks([17,18,19]);axes[1].legend(fontsize=9);axes[1].grid(alpha=.25)
    fig.tight_layout();fig.savefig(output/'composition-fronts.png',dpi=180);plt.close(fig)

    table=[]
    for types in ('A','B','AB','AAAA'):
        pair=sorted([r for r in rows if r['instance']=='open-followup-'+types],key=lambda r:r['configuration'])
        h,l=pair;costs=', '.join(f'({b},{w})' for b,w in h['front'])
        table.append(f"| {types} | {costs} | {h['search_seconds']:.3f} | {l['search_seconds']:.3f} | {h['expansions']:,} | {h['generations']:,} |")
    text='''# Open-room composition: proof, four-room calibration and heterogeneous control

The 2026-10-15 follow-up completes the general identical-room argument and
calibrates a four-room map. **All eight searches completed with exact references;
all 24 policies passed original-PDDL replay.** Four A rooms give five Pareto
points in about 4.8 seconds. The tested heterogeneous pair gives three points,
not four: changing room size alone did not preserve both mixed trade-offs.

## General identical-room result

The [composition argument](open-room-composition.md) gives the complete front
for `k >= 1` copies of the previous three-tile-port room A:

```
(best, worst) = (11k−6+j, 27k−11−4j), j=0,...,k.
```

This is a **computer-assisted local lemma plus an analytic interface argument**,
not a proof-assistant formalization or an extrapolation from four measurements.
The local certificate checks all 1,179,648 stationary assignments using original
PDDL actions/outcomes. Its finite cost pairs are (5,16), (6,12), (6,14);
the last is dominated. BFS over all possible action outcomes independently
shows that even an unconstrained favorable path requires at least five actions.

Bends make each port tip a mandatory cut state even under two-tile slips.
A finite-worst policy cannot return across an interface without a cycle.
The connector costs (6,11), and local best/worst costs add. Cyclic proper policies
cannot beat the finite all-fast policy's best cost, so add no Pareto point.
Tests explicitly remove port tips from the full one-/two-tile outcome graph
and confirm that none can be bypassed in the checked constructions.

## Fixed native checks

| Layout | Complete Pareto front | FD/hmax search s | FD/LM-cut search s | Expansions, either | Generations, either |
|---|---|---:|---:|---:|---:|
'''+'\n'.join(table)+'''

These are single unprofiled measurements, not repeated speedup comparisons.
Search timings exclude preprocessing/setup and replay. All input fronts were
independently enumerated and every available geometric action/outcome was
compared against typed original PDDL. Five targeted tests passed, including the
full local certificate, four-room and mixed references, interface cuts, prior
geometry preservation and the heterogeneous domination calculation.

The four-room input retains the exact geometry of the earlier generator's
four-copy construction. It has 81 reachable strong policies but only five
Pareto cost pairs. This is the last size increase run in this round.

![Identical-room fronts and the dominated mixed choice](figures/open-room-followup/composition-fronts.png)

## Heterogeneous result and its limitation

![Room designs A and B and their connection](figures/open-room-followup/heterogeneous-maps.png)

A is the preserved 3×4 open room (eleven ice tiles, one corner wall). B is a
new 5×4 open room (nineteen ice tiles, one bottom-right wall), with the same
three-tile port lengths and entrance/exit rows. Its local front is (6,19),
(7,14). Neither interior is partitioned into narrow routes; only external
ports and connectors are one tile wide.

Adding connector costs (6,11), the four combinations of local Pareto choices
are:

| A choice | B choice | Combined costs | Outcome |
|---|---|---|---|
| Fast | Fast | (17,46) | Pareto |
| Safe | Fast | (18,42) | Dominated by (18,41) |
| Fast | Safe | (18,41) | Pareto |
| Safe | Safe | (19,37) | Pareto |

Both rooms sacrifice one best-case action for their safer option. Their mixed
choices therefore tie on best cost, and only the better worst cost survives.
Different local absolute costs do not by themselves create four points.
For this A, a two-option B with a best-cost sacrifice of at least two and a
worst-cost improvement of at least five would make all four combinations
strictly ordered in opposite directions, provided the same isolation conditions
hold and neither room adds a cyclic Pareto point.

The wider B and mixed AB nevertheless offer useful difficulty controls: B
retains two front points while requiring substantially more search than A;
AB takes roughly as long as four A rooms despite having only three points.
These observations do not establish a general runtime relationship.

## Adaptive heterogeneous screening

Bounded geometric screens varied room dimensions, port rows/directions and
small tile changes. All candidates, limits and rejected results remain in
`discovery.json`, `variants.json`, `port-variants.json`, `wall-variants.json`
and `edge-variants.json` under the ignored study directory. These are adaptive,
partly overlapping screening batches, not a representative benchmark sample.
Some enumerations hit their limits; those cases remain unknown. Rejected
geometric candidates did not all receive original-PDDL/native audits.

No suitable four-point heterogeneous pair was established in this bounded
search. This is a limitation of the present exploration, not an impossibility
result for open FrozenLake maps. B/AB were retained explicitly as a negative
control and calibrated only after their full independent references were fixed.

## Resources and reproducibility

The profiles ran sequentially in tmux, with two heuristic jobs each, seed zero,
600 seconds/job, 6,000,000 KB virtual memory/job and at most four workers.
''' + f'''
One-second resource samples observed up to {resources['maximum_active_planners']} active planners,
{resources['maximum_combined_planner_rss_mib']:.0f} MiB combined planner resident memory, and at least
{resources['minimum_available_gib']:.1f} GiB available system memory ({resources['samples']} samples).
These are sampled observations, not exact peaks; short phases may be missed.
''' + '''
Planner source was unchanged. Inputs, the certificate verifier, composition
argument and execution definitions were frozen at `2f1e4a4`. Earlier inputs,
ICAPS data, campaign definitions and journal fixed profiles remain intact.
The [campaign guide](../campaigns/journal_frozenlake_open_followup/README.md)
gives commands, profile order and the independent oracle's declared limits.

Ignored evidence resides in `outputs/frozenlake-open-composition/`: screening
JSON/scripts, `four-oracle.json`, `base-certificate.json`/`.log`, `tests.log`,
dry-run manifests, `driver.py`, `driver.log`, `status.json`, `resources.csv`,
the four `*-analysis/` folders and `report/`. Report JSON preserves measurements,
the local certificate, and manifest/analysis hashes.

Run directories:

'''+'\n'.join('- `'+p['run']+'`.' for p in provenance)+'''

Regenerate figures, data and this report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_followup.report --analysis-root outputs/frozenlake-open-composition --output outputs/frozenlake-open-composition/report
```

Reviewed PNG copies and generated-source hashes are registered in the
[figure manifest](figures/manifest.json).

The identical-room family is now supported by a general argument and a
millisecond-to-several-second calibration ladder through five Pareto points.
Keep B/AB as candidate difficulty controls. Further heterogeneous discovery
should target different trade-off increments explicitly; no additional size
increase or full campaign is justified by this round alone.
'''
    (output/'report.md').write_text(text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();generate(args.analysis_root,args.output)


if __name__=='__main__':main()
