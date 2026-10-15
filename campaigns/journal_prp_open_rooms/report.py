"""Summarize saved PRP probes and illustrate actual cyclic/strong policies."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
import networkx as nx
import numpy as np

from analysis.prp_replay import OriginalTask
from analysis.frozenlake_tradeoffs import evaluate
from analysis.serial_tradeoff_oracle import original_actions
from analysis.validate_policies import parse_policy

ROOT=Path(__file__).resolve().parents[2]
ORDER=('open-followup-A','open-rooms-k02-p3','open-rooms-k03-p3','open-followup-AAAA','open-followup-B','open-followup-AB')
NAMES=dict(zip(ORDER,('1 A room','2 A rooms','3 A rooms','4 A rooms','Wider B','Mixed AB')))


def point(name):
    match=re.fullmatch(r'tile_(\d+)_(\d+)',name)
    if not match:raise ValueError('Expected nonnegative room tile coordinates')
    return tuple(map(int,match.groups()))


def prp_graph(domain,problem,folder):
    task=OriginalTask(domain,problem,folder)
    graph=nx.DiGraph();seen={task.initial};pending=deque([task.initial])
    def position(state):
        positions=[terms[0] for predicate,terms in state if predicate=='at']
        if len(positions)!=1:raise ValueError('Expected one position')
        return point(positions[0])
    while pending:
        state=pending.popleft();source=position(state);graph.add_node(source)
        if task.holds(task.problem.goal,state,{}):continue
        for target_state in task.successors(state):
            target=position(target_state);graph.add_edge(source,target)
            if target_state not in seen:seen.add(target_state);pending.append(target_state)
    return graph


def boand_graph(domain,problem,policy,record):
    strategy=parse_policy(policy);actions=original_actions(domain,problem)
    initial=f"tile_{record['start'][0]}_{record['start'][1]}";goal=f"tile_{record['goal'][0]}_{record['goal'][1]}"
    pending=deque([initial]);seen={initial};graph=nx.DiGraph()
    while pending:
        source=pending.popleft();graph.add_node(point(source))
        if source==goal:continue
        selected=strategy[frozenset({f'(at {source})'})].strip('()')
        outcomes=next(a['outcomes'] for a in actions[source] if a['action']==selected)
        for target in outcomes:
            graph.add_edge(point(source),point(target))
            if target not in seen:seen.add(target);pending.append(target)
    return graph


def draw_policy(ax,record,graph,title):
    matrix=np.zeros((record['height'],record['width']))
    for x,y,kind in record['cells']:
        if kind=='ice':matrix[y,x]=1
    ax.imshow(matrix,origin='lower',cmap=ListedColormap(['#d7dde3','#ffffff']),vmin=0,vmax=1)
    cyclic=set()
    for component in nx.strongly_connected_components(graph):
        if len(component)>1:cyclic.update((u,v) for u,v in graph.edges if u in component and v in component)
    cyclic.update((u,v) for u,v in graph.edges if u==v)
    for source,target in graph.edges:
        ax.annotate('',target,source,arrowprops=dict(arrowstyle='->',color='#bb453d' if (source,target) in cyclic else '#2e719e',
                     lw=1.4,connectionstyle='arc3,rad=.12',shrinkA=4,shrinkB=4))
    if graph.nodes:ax.scatter(*zip(*graph.nodes),s=15,color='#344b5e',zorder=3)
    for p,t,c in ((record['start'],'S','#1e6d46'),(record['goal'],'G','#8b2840')):
        ax.text(p[0],p[1]-.25,t,ha='center',va='center',weight='bold',color=c,fontsize=12)
    ax.set_xticks([]);ax.set_yticks([])
    ax.set_xticks(np.arange(-.5,record['width'],1),minor=True);ax.set_yticks(np.arange(-.5,record['height'],1),minor=True)
    ax.grid(which='minor',color='#a8b2bc',lw=.4,alpha=.7);ax.tick_params(which='both',bottom=False,left=False)
    ax.set_title(title,fontsize=12,pad=12)
    return len(cyclic)


def generate(artifact_root,output):
    output.mkdir(parents=True,exist_ok=True)
    state=json.loads((artifact_root/'status.json').read_text())
    if state['phase']!='finished':raise ValueError('Wait for PRP execution/replay/analysis')
    rows=[];manifests=[];provenance=[]
    for profile in ('smoke','probe'):
        run=Path(state[profile+'_directory']);report_file=run/'comparison/report.json'
        report=json.loads(report_file.read_text());manifest=json.loads((run/'manifest.json').read_text())
        if report['issues']:raise ValueError('Planner discrepancy requires investigation')
        rows.extend(report['rows']);manifests.append(manifest)
        provenance.append({'run':str(run.relative_to(ROOT)),
                           'manifest_sha256':hashlib.sha256((run/'manifest.json').read_bytes()).hexdigest(),
                           'analysis_sha256':hashlib.sha256(report_file.read_bytes()).hexdigest()})
    rows=sorted(rows,key=lambda r:ORDER.index(r['instance']))
    if len(rows)!=6 or {r['instance'] for r in rows}!=set(ORDER):raise ValueError('Unexpected selection')
    if manifests[0]['planner_provenance']!=manifests[1]['planner_provenance']:raise ValueError('PRP installation changed')
    if not all(r['valid_proper_policy'] and r['policy_kind']=='strong_cyclic' and r['quality_relation']=='dominated_by_boand'
               and r['costs'][0]==min(b for b,w in r['front']) for r in rows):
        raise ValueError('Observed results differ from this report conclusion')
    for r in rows:
        if not all(v['first_costs'][0]==r['costs'][0] and v['first_costs'][1]<999999 for v in r['boand'].values()):
            raise ValueError('First BOAND policies do not share the claimed best cost')
    data={'rows':rows,'provenance':provenance,'prp_provenance':manifests[0]['planner_provenance']}
    (output/'report-data.json').write_text(json.dumps(data,indent=2)+'\n')

    labels=[NAMES[r['instance']] for r in rows];x=np.arange(len(rows));width=.25
    fig,ax=plt.subplots(figsize=(10,4.5))
    for offset,values,color,label in ((-width,[r['prp_policy_construction_seconds'] for r in rows],'#c77a32','PRP final cyclic policy (bound)'),
             (0,[r['boand']['FD hmax']['first_search_seconds'] for r in rows],'#347ca5','BOAND*/hmax first strong policy'),
             (width,[r['boand']['FD hmax']['complete_search_seconds'] for r in rows],'#849cab','BOAND*/hmax complete front')):
        ax.bar(x+offset,values,width,color=color,label=label)
    ax.set(yscale='log',ylabel='Search / construction seconds (log scale)',title='One observation per input: different solution guarantees')
    ax.set_xticks(x,labels);ax.grid(axis='y',alpha=.2);ax.legend(fontsize=9)
    fig.tight_layout();fig.savefig(output/'construction-times.png',dpi=180);plt.close(fig)

    reference=next(r for r in json.loads((ROOT/'campaigns/journal_prp_open_rooms/references.json').read_text())['references'] if r['instance']=='open-followup-A')
    record=next(r for r in json.loads((ROOT/reference['definition_source']).read_text())['instances'] if r['instance']=='open-followup-A')
    domain=ROOT/'benchmarks/journal_tradeoffs/open_followup/domain.pddl';problem=domain.with_name('open-followup-A.pddl')
    folder=Path(state['smoke_directory'])/'frozenlake/open-followup-A'
    policies=sorted((ROOT/reference['boand_run']).rglob('*.boand.*.out'),key=lambda p:int(p.name.split('.boand.')[1].split('.')[0]))
    # This run contains only the selected A input; the first export is its first policy.
    first=policies[0]
    pg=prp_graph(domain,problem,folder);bg=boand_graph(domain,problem,first,record)
    if nx.is_directed_acyclic_graph(pg) or not nx.is_directed_acyclic_graph(bg):raise ValueError('Policy-kind figure disagrees with replay')
    start,goal=tuple(record['start']),tuple(record['goal'])
    if evaluate({s:tuple(pg.successors(s)) for s in pg},start,goal)!=(5,float('inf')) or evaluate({s:tuple(bg.successors(s)) for s in bg},start,goal)!=(5,16):
        raise ValueError('Illustrated graph costs disagree with replay')
    fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    draw_policy(axes[0],record,pg,'PRP: best 5, worst infinity')
    draw_policy(axes[1],record,bg,'BOAND* first policy: best 5, worst 16')
    fig.legend(handles=[Line2D([0],[0],color='#bb453d',lw=2,label='Outcome edge in a cycle'),
                        Line2D([0],[0],color='#2e719e',lw=2,label='Other outcome edge')],loc='lower center',bbox_to_anchor=(.5,.06),ncol=2,frameon=False)
    fig.text(.5,.01,'Arrows show all original-PDDL outcomes of the selected action at each reachable state.',ha='center',fontsize=10)
    fig.subplots_adjust(bottom=.18,top=.88)
    fig.savefig(output/'policy-comparison.png',dpi=180,bbox_inches='tight');plt.close(fig)
    (output/'policy-sources.json').write_text(json.dumps({'prp_policy':str((folder/'policy.out').relative_to(ROOT)),
        'prp_sha256':hashlib.sha256((folder/'policy.out').read_bytes()).hexdigest(),
        'boand_policy':str(first.relative_to(ROOT)),'boand_sha256':hashlib.sha256(first.read_bytes()).hexdigest()},indent=2)+'\n')

    table=[];times=[]
    for r in rows:
        same=next(p for p in r['front'] if p[0]==r['costs'][0])
        safest=min(r['front'],key=lambda p:p[1]);h=r['boand']['FD hmax'];l=r['boand']['FD lmcut']
        table.append(f"| {NAMES[r['instance']]} | ({r['costs'][0]}, infinity) | ({same[0]},{same[1]}) | ({safest[0]},{safest[1]}) | {len(r['front'])} |")
        times.append(f"| {NAMES[r['instance']]} | {r['prp_policy_construction_seconds']:.4f} | {r['prp_invocation_seconds']:.3f} | {h['first_search_seconds']:.4f} / {l['first_search_seconds']:.4f} | {h['complete_search_seconds']:.4f} / {l['complete_search_seconds']:.4f} |")
    revision=manifests[0]['planner_provenance']['revision']
    peak=max(r['peak_child_rss_kb'] for r in rows)/1024
    text='''# PRP on verified open-room FrozenLake instances

The six-case probe on 2026-10-15 found **6/6 proper PRP policies, all strong
cyclic and none strong**. Every policy attains the minimum best-case cost but
has infinite worst cost. Every result is dominated by a BOAND* strong policy
with the same best cost and finite worst cost. No weak export, timeout, replay
failure or reference discrepancy occurred.

PRP is satisficing and targets strong-cyclic solvability; this configuration
has no BOAND bi-objective optimality guarantee. The results do not establish
that PRP cannot produce strong policies under another configuration.

## Quality

| Input | PRP costs | BOAND same-best strong point | BOAND minimum-worst point | Front size |
|---|---|---|---|---:|
'''+'\n'.join(table)+'''

BOAND's **first** policy already provides the same-best finite-worst improvement
in every case, with both native heuristics. Completing its front then adds
safer alternatives with larger best costs. The minimum-worst point can differ
from the same-best point; neither should be presented as one policy having all
component minima. Infinity is never treated as a finite ratio.

![Actual one-room policy graphs](figures/prp-open-rooms/policy-comparison.png)

The figure replays the actual exported one-room policies against original PDDL.
Red edges belong to reachable directed cycles. PRP's policy is proper: every
reachable state can reach the goal, so this is a valid strong-cyclic policy,
not a weak policy. Its cycles allow arbitrarily long executions, explaining the
infinite worst cost. The BOAND first policy is acyclic.

## Timing observations

| Input | PRP policy construction s | PRP whole invocation s | BOAND first policy s, hmax / LM-cut | BOAND complete front s, hmax / LM-cut |
|---|---:|---:|---:|---:|
'''+'\n'.join(times)+'''

![Construction and search observations](figures/prp-open-rooms/construction-times.png)

The larger examples show PRP quickly finding a cyclic policy while BOAND spends
more search effort obtaining a finite-worst policy and the complete front. On
the smallest case BOAND's first strong policy is faster in the recorded runs.
There is **one PRP observation per case**, and BOAND measurements are reused
from their completed, replayed native runs; BOAND was not rerun here.

These are not statistically established speedups or equal-output comparisons.
PRP timing starts at wrapper search launch and ends after final construction,
a conservative bound for the first final closed policy. It excludes translation
but includes internal policy evaluation/repair. Whole invocation includes
translation and startup. BOAND reports internal first-policy and complete-front
search times. PRP ran up to four jobs concurrently; prior BOAND profiles had
the same four-worker cap but two active jobs, so contention also differs.

## Execution, validation and resources

The six existing inputs were frozen in a new manifest without copying or
changing benchmark files. A one-room PRP smoke check preceded the other five.
Each invocation used seed zero, 600 seconds including translation, 6,000,000 KB
virtual memory and at most four workers. Profiles ran sequentially in tmux;
replay used the same time/memory/concurrency bounds after execution.

PRP used the established FF/lazy-greedy repair configuration with
`--random-seed 0 --dump-policy 2 --trials 0 --jic-limit 600`. Only the final
simulator is disabled; internal quality evaluation remains unchanged. The
installation stays outside this repository. Its revision is `'''+revision+'''`,
with local installation changes and exact wrapper/binary/translator hashes
recorded in each manifest. Hashes were checked before and after execution.

Every export was replayed against original PDDL, checking applicability, every
outcome, reverse goal reachability and best/worst costs. PRP success flags alone
were not accepted as validation. BOAND complete fronts, first-policy timings
and prior replay records were checked against pinned hashes. Twelve targeted
selection, replay and quality tests passed. The full ICAPS PRP definitions,
inputs and archives remain unchanged; its dry-run scheduling/configuration
matched before and after adding explicit campaign support to the executor.

''' + f'''Maximum recorded per-invocation child-process RSS was {peak:.1f} MiB. This is
not an aggregate concurrent-process peak. The one-second system monitor missed
all active-job intervals because these runs were so short, so it does not
provide a useful concurrent resource measurement. No memory-limit failure occurred.
''' + '''
## Provenance

Execution/analysis definitions were frozen at `9b6808a`. The
[campaign guide](../campaigns/journal_prp_open_rooms/README.md) gives reproduction
commands. The [reference manifest](../campaigns/journal_prp_open_rooms/references.json)
pins existing inputs, complete costs, original BOAND runs and replay hashes.

PRP runs:

'''+'\n'.join('- `'+p['run']+'`.' for p in provenance)+'''

Each run contains execution logs, exported policies, original-PDDL replay,
source snapshots, installed-planner hashes and `comparison/report.json`.
Ignored summary evidence is in `outputs/prp-open-rooms/`, including the two
profile dry runs, legacy dry-run comparison, `tests.log`, `driver.py`,
`driver.log`, `status.json` and `report/`. The report JSON records all measurements;
`policy-sources.json` records the illustrated export hashes.

Regenerate this report, figures and data:

```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python -m campaigns.journal_prp_open_rooms.report --artifact-root outputs/prp-open-rooms --output outputs/prp-open-rooms/report
```

Reviewed PNG copies and generated-source hashes are registered in the
[figure manifest](figures/manifest.json).

For this family, first-proper-policy coverage alone hides the quality difference:
both planners cover every case, but PRP returns no finite-worst policy in this
seed-zero probe. Retain first-strong-policy time and Pareto-front recovery as
quality-sensitive metrics in broader comparisons. No full suite was launched.
'''
    (output/'report.md').write_text(text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact-root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();generate(args.artifact_root,args.output)


if __name__=='__main__':main()
