"""Check the closed-form optimum for width-5 top-entry rooms (h >= 4).

The all-height argument is documented in docs/studies/frozenlake/frozenlake-top-entry-report.md.
A Bellman subsolution bounds every strong policy's worst cost; the explicit
stationary witness attains both that bound and the displacement best bound.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import tempfile
from .frozenlake_top_entry_probe import room
from .serial_tradeoff_oracle import original_actions
from .frozenlake_tradeoffs import evaluate
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,label


def certificate(height):
    if isinstance(height,bool) or not isinstance(height,int) or height<4:raise ValueError('Height must be an integer >= 4')
    record=room(height)
    with tempfile.TemporaryDirectory(prefix='top-entry-certificate-') as tmp:
        problem=Path(tmp)/'problem.pddl';problem.write_text(render(record));actions=original_actions(DOMAIN,problem)
    def coord(s):
        x,y=map(int,s.split('_')[1:]);return x-4,y-1
    def potential(s):
        x,y=coord(s)
        if x>=5:return height+x+2
        if y==1:return x+3
        if y==0:return 13-x
        return 10+y-x
    potentials={s:potential(s) for s in actions}
    initial,goal=label(record['start']),label(record['goal'])
    assert potentials[goal]==0 and potentials[initial]==height+9
    for s,choices in actions.items():
        if s!=goal:
            for action in choices:assert potentials[s]<=1+max(potentials[t] for t in action['outcomes'])
    graph={};seen={initial};queue=deque([initial])
    while queue:
        s=queue.popleft()
        if s==goal:graph[s]=();continue
        x,y=coord(s)
        direction='left' if x>=5 or y==1 else 'down' if y>=3 or (y==2 and x==4) else 'right' if y==2 else 'up'
        selected=next(a for a in actions[s] if a['action'].split()[0].split('-to-')[0]==direction)
        graph[s]=tuple(selected['outcomes'])
        for t in graph[s]:
            assert potentials[t]<potentials[s]
            if t not in seen:seen.add(t);queue.append(t)
    pair=evaluate(graph,initial,goal);expected=((height+1)//2+4,height+9)
    assert pair==expected
    return {'height':height,'front':[pair],'best_displacement_lower_bound':expected[0],
            'worst_potential_lower_bound':height+9,'potentials':potentials,'witness':graph,
            'domain_sha256':hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
            'problem_sha256':hashlib.sha256(render(record).encode()).hexdigest()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);args=parser.parse_args()
    results=[certificate(h) for h in [*range(4,13),16,20,40]]
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(results,indent=2)+'\n')
    print([(r['height'],r['front']) for r in results])

if __name__=='__main__':main()
