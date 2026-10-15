"""Render open-room layouts and report saved, validated native checks."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle, Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def draw(ax, record, title):
    matrix = np.zeros((record['height'], record['width']))
    interior = {(ox+x,oy+y) for ox,oy in record['room_origins'] for x in range(3) for y in range(4)}
    for x,y,kind in record['cells']:
        if kind == 'ice':
            matrix[y,x] = 1 if (x,y) in interior else 2
    ax.imshow(matrix,origin='lower',cmap=ListedColormap(['#cbd2d9','#ffffff','#a8d1f0']),vmin=0,vmax=2)
    for number,(x,y) in enumerate(record['room_origins'],1):
        ax.add_patch(Rectangle((x-.5,y-.5),3,4,fill=False,ec='#3b5368',lw=1.4))
        if record['stages'] > 1:
            ax.text(x+1,y+3.65,f'Room {number}',ha='center',fontsize=10)
    for point,text,color in ((record['start'],'S','#20704c'),(record['goal'],'G','#9b3444')):
        ax.text(*point,text,color=color,ha='center',va='center',fontsize=12,weight='bold')
    ax.set_xticks([]);ax.set_yticks([])
    ax.set_xticks(np.arange(-.5,record['width'],1),minor=True)
    ax.set_yticks(np.arange(-.5,record['height'],1),minor=True)
    ax.grid(which='minor',color='#8999a7',lw=.5,alpha=.6)
    ax.tick_params(which='both',bottom=False,left=False,labelbottom=False,labelleft=False)
    ax.set_title(title,fontsize=12,pad=12)


def generate(analysis_root,output):
    output.mkdir(parents=True,exist_ok=True)
    state=json.loads((analysis_root/'status.json').read_text())
    if state['phase']!='finished':
        raise ValueError('Wait for all searches and replays')
    definitions=json.loads((ROOT/'benchmarks/journal_tradeoffs/open_rooms/generation.json').read_text())
    records={r['instance']:r for r in definitions['instances']}
    rows,provenance=[],[]
    policy_count=0
    planner_hashes=None
    for profile in ('smoke','control','connected','extension'):
        file=analysis_root/(profile+'-analysis')/'report.json'
        report=json.loads(file.read_text())
        checks=json.loads(file.with_name('validation.json').read_text())
        if report['issues'] or report['errors']:
            raise ValueError('Validation did not establish complete references')
        run=Path(state[profile+'_directory'])
        manifest=json.loads((run/'manifest.json').read_text())
        if planner_hashes is None:planner_hashes=manifest['planner_files']
        if manifest['planner_files']!=planner_hashes:
            raise ValueError('Planner source changed during checks')
        if (manifest['timeout_seconds'],manifest['memory_kb'],manifest['parallel_runs'],manifest['pythonhashseed'])!=(600,6000000,4,'0'):
            raise ValueError('Unexpected execution limits')
        provenance.append({'run':str(run.relative_to(ROOT)),
                           'manifest_sha256':hashlib.sha256((run/'manifest.json').read_bytes()).hexdigest(),
                           'analysis_sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
        for row in report['rows']:
            record=records[row['instance']]
            check=checks['/'.join([row['configuration'],'frozenlake',row['instance']])]
            if not row['completed'] or row['front']!=record['front'] or check['status']!='valid':
                raise ValueError('Front/replay gate failed')
            if len(check['policies'])!=len(record['front']):
                raise ValueError('Emitted-policy count differs from expected front')
            policy_count+=len(check['policies'])
            rows.append({**row,'stages':record['stages'],'ports':record['ports']})
    if len(rows)!=10 or policy_count!=24:
        raise ValueError('Unexpected bounded-study selection')
    samples=list(csv.DictReader((analysis_root/'resources.csv').open()))
    resources={'samples':len(samples),
               'minimum_available_gib':min(int(s['available_kb']) for s in samples)/1024**2,
               'maximum_combined_planner_rss_mib':max(int(s['planner_rss_kb']) for s in samples)/1024,
               'maximum_active_planners':max(int(s['planner_jobs']) for s in samples)}
    (output/'report-data.json').write_text(json.dumps({'rows':rows,'policy_count':policy_count,
        'provenance':provenance,'resources':resources},indent=2)+'\n')

    fig=plt.figure(figsize=(12,7))
    layout=fig.add_gridspec(2,2,width_ratios=(1,2.3),height_ratios=(1.3,1),hspace=.43,wspace=.2)
    draw(fig.add_subplot(layout[0,0]),records['verified03-control'],'Original open room\n(2,10), (3,4)')
    draw(fig.add_subplot(layout[0,1]),records['open-rooms-k01-p3'],'Same interior, three-tile ports\n(5,16), (6,12)')
    draw(fig.add_subplot(layout[1,:]),records['open-rooms-k02-p3'],'Two rooms joined by a narrow bent corridor; travel from S at right to G at left')
    fig.legend(handles=[Patch(fc='#ffffff',ec='#8999a7',label='Room ice'),Patch(fc='#a8d1f0',label='Exterior corridor ice'),Patch(fc='#cbd2d9',label='Wall')],
               loc='lower center',ncol=3,frameon=False)
    fig.subplots_adjust(bottom=.1,top=.94)
    fig.savefig(output/'open-room-maps.png',dpi=180,bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4.4))
    for stages in (1,2,3):
        record=records[f'open-rooms-k{stages:02d}-p3']
        ax.plot(*zip(*record['front']),'o-',label=f"{stages} room(s): {len(record['front'])} pairs")
    ax.set(xlabel='Best-case cost',ylabel='Worst-case cost',title='Connected open rooms: independently verified Pareto fronts')
    ax.legend();ax.grid(alpha=.25);fig.tight_layout()
    fig.savefig(output/'open-room-fronts.png',dpi=180);plt.close(fig)

    table=[]
    for record in definitions['instances']:
        h,l=sorted([r for r in rows if r['instance']==record['instance']],key=lambda r:r['configuration'])
        costs=', '.join(f'({b},{w})' for b,w in record['front'])
        name={'verified03-control':'Original open room','open-rooms-k01-p2':'One room, two-tile ports'}.get(record['instance'],f"{record['stages']} room(s), three-tile ports")
        table.append(f"| {name} | {costs} | {h['search_seconds']:.4f} | {l['search_seconds']:.4f} |")
    text='''# Open FrozenLake rooms connected through narrow corridors

The 2026-10-15 follow-up successfully connects copies of the previous open
`verified-03` map. **Two connected rooms have three finite Pareto points;
three connected rooms have four.** Both native heuristics match the independent
references. All ten searches complete and all 24 policies pass original-PDDL
replay. No planner source or original benchmark input was changed.

## Open interiors, narrow connections

![Original room, ported room and two-room composition](figures/frozenlake-open-rooms/open-room-maps.png)

Each room retains the original 3×4 tile layout: eleven ice tiles and the wall
at local `(2,0)`. No additional walls partition its interior. The original
start is `(1,2)` and goal is `(0,1)`. Composition moves the initial boundary
outside the room: a three-tile entrance reaches the right boundary at row 2,
and a three-tile exit leaves the left boundary at row 1. For multiple rooms,
only the last exterior exit is a PDDL goal.

A one-tile-wide connector runs down two tiles, left six and up three between
successive port tips. Bends at those tips prevent slipping past an interface.
All adjacency remains standard rectangular-grid adjacency; all actions and
unit costs come from the unchanged original FrozenLake domain.
Tests check every original room tile and verify that each room has exactly
two exterior contacts, at the intended entrance and exit.

Adding ports changes action outcomes and terminal boundaries. Therefore the
original costs cannot be assumed to survive unchanged: the successful ported
room has costs **(5,16) and (6,12)** rather than (2,10) and (3,4).

## Verified fronts and search times

| Layout | Complete Pareto front | FD/hmax search s | FD/LM-cut search s |
|---|---|---:|---:|
'''+'\n'.join(table)+'''

![Finite fronts for one through three connected rooms](figures/frozenlake-open-rooms/open-room-fronts.png)

For the three-tile-port cases, the connector has best/worst costs (6,11).
The observed fronts agree with adding the two ported-room trade-offs and these
connector costs. The two mixed choices in a two-room chain both give (17,39),
so there are three distinct points. For the checked counts, costs fit
`(11k−6+j, 27k−11−4j)`, `j=0,...,k`. This study does not establish a theorem
for all larger open-room chains.

A ported room has three reachable strong policies but only two Pareto cost
pairs. Independent enumeration finds 9 and 27 strong policies for two and three
rooms. All front points have finite worst cost; cyclic proper policies add no
nondominated point because a finite policy attains the minimum proper best cost.

These are single unprofiled measurements, not repeated timing comparisons or
heuristic speedup estimates. Search time excludes preprocessing and replay.
The more open rooms add useful search difficulty while retaining multiple
finite trade-offs; no larger chains or full suite were run.

## Adaptive discovery and controls

Before freezing the native checks, a bounded independent search evaluated four
exit-only lengths and 27 combinations of right-entrance row/length and exit
length. The selected three-tile port design is an adaptive discovery, not an
unbiased benchmark sample. All candidates and results are retained, including
failures to preserve the front.

The two-tile-port control demonstrates that connecting open rooms is not a
purely structural operation: it reduces the complete front to **(4,10)**.
Many sampled entrance placements likewise become singletons. The original
room control reproduces (2,10) and (3,4). Both controls were included in native
execution, rather than reporting only successful compositions.

## Correctness and resources

Every fixed front was independently computed by complete reachable strong-policy
enumeration and a strong-cyclic winning-region/shortest-path bound. All available
geometric actions/outcomes were compared to typed original-PDDL preconditions
and effects. Every emitted policy was then replayed against the original PDDL
using the previously validated FrozenLake-specific interpreter. Four targeted
tests passed, including complete fronts, room/contact preservation,
deterministic regeneration, domain identity and invalid-parameter checks.

The four profiles ran sequentially in detached tmux, with seed zero,
600 seconds/job, 6,000,000 KB virtual memory/job and at most four workers.
''' + f'''
One-second samples observed up to {resources['maximum_active_planners']} active planner processes,
{resources['maximum_combined_planner_rss_mib']:.0f} MiB combined planner resident memory, and at least
{resources['minimum_available_gib']:.1f} GiB available system memory ({resources['samples']} samples).
These are sampled values, not exact peaks; brief phases may be missed.
''' + '''
## Provenance and next use

Inputs and execution definitions were frozen at `e382db3`. The
[campaign guide](../campaigns/journal_frozenlake_open_rooms/README.md) gives
profiles, limits and reproduction commands. Source inputs, frozen ICAPS data
and existing campaign profiles remain unchanged.

Ignored evidence is retained in `outputs/frozenlake-open-rooms/`:
`port-discovery.json`, `port-discovery.log`, `chain-discovery.json`, exploratory
scripts, dry-run manifests, `tests.log`, `driver.py`, `driver.log`, `status.json`,
`resources.csv`, four `*-analysis/` folders and `report/`. The report JSON records
numerical measurements and manifest/analysis hashes.

Native run directories:

'''+'\n'.join('- `'+p['run']+'`.' for p in provenance)+'''

Regenerate figures, numerical data and this report:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_frozenlake_open_rooms.report --analysis-root outputs/frozenlake-open-rooms --output outputs/frozenlake-open-rooms/report
```

Reviewed PNG copies and their generated-source hashes are registered in the
[figure manifest](figures/manifest.json).

The construction now provides the requested open-room alternative to narrow
staircase stages. A useful follow-up is to establish its general interface
argument, then calibrate larger chains or larger open-room variants. Retain the
port-length control and keep this adaptive collection separate from final paper
selection until broader domain coverage and repeated timing checks are available.
'''
    (output/'report.md').write_text(text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    generate(args.analysis_root,args.output)


if __name__=='__main__':
    main()
