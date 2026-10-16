"""Finite lower-bound certificate for width-5 rooms of every height >= 5.

The analytic extension argument is in docs/studies/frozenlake/frozenlake-width5-family.md.
This checks its finite local lemmas against original PDDL, including both
shortest favorable paths, Bellman subsolutions and unchanged lifted witnesses.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import tempfile
from .finite_policy_oracle import front,minimax
from .frozenlake_tradeoffs import evaluate
from .serial_tradeoff_oracle import original_actions
from experiment_support.benchmark_generators.frozenlake_rooms import grid
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,label


def certificate():
    with tempfile.TemporaryDirectory(prefix='width5-certificate-') as tmp:
        def task(h):
            record=grid(5,h,1);problem=Path(tmp)/f'h{h}.pddl';problem.write_text(render(record))
            actions={s:[tuple(a['outcomes']) for a in opts] for s,opts in original_actions(DOMAIN,problem).items()}
            return record,actions
        record,actions=task(5);initial,goal=label(record['start']),label(record['goal'])
        reverse={}
        for s,opts in actions.items():
            if s==goal:continue
            for outs in opts:
                for t in outs:reverse.setdefault(t,set()).add(s)
        distances={goal:0};queue=deque([goal])
        while queue:
            s=queue.popleft()
            for t in reverse.get(s,()):
                if t not in distances:distances[t]=distances[s]+1;queue.append(t)
        paths=[]
        def visit(s,chosen):
            if s==goal:paths.append(dict(chosen));return
            for outs in actions[s]:
                for t in outs:
                    if distances.get(t)==distances[s]-1:visit(t,{**chosen,s:outs})
        visit(initial,{})
        assert distances[initial]==6 and len(paths)==2
        cap=len(actions)
        def potential(restricted):
            d,_=minimax(restricted,goal)
            return {s:d.get(s,cap) for s in actions}
        cases=[{'name':'global minimum worst','fixed':{},'potential':potential(actions)}]
        for i,path in enumerate(paths):
            restricted={**actions,**{s:(outs,) for s,outs in path.items()}}
            cases.append({'name':f'shortest path {i+1}','fixed':path,'potential':potential(restricted)})
        assert cases[0]['potential'][initial]==15
        assert min(c['potential'][initial] for c in cases[1:])==20
        base=front(actions,initial,goal);assert base['front']==[(6,20),(7,15)]
        checked=[]
        for height in (5,6,7,8,10,20,40):
            other,expanded=task(height);ox,oy=record['room_origins'][0]
            def project(s):
                x,y=map(int,s.split('_')[1:]);return label((x,min(y,oy+4)))
            for case in cases:
                lifted={s:case['potential'][project(s)] for s in expanded}
                assert lifted[goal]==0
                for s,opts in expanded.items():
                    if s==goal:continue
                    choices=(case['fixed'][s],) if s in case['fixed'] else opts
                    if s in case['fixed']:assert case['fixed'][s] in opts
                    for outcomes in choices:assert lifted[s]<=1+max(lifted[t] for t in outcomes)
            for witness in base['witnesses']:
                graph=witness['graph']
                assert all(not outs or outs in expanded[s] for s,outs in graph.items())
                assert evaluate(graph,initial,goal)==witness['costs']
            checked.append(height)
        return {'domain_sha256':hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
                'base_problem_sha256':hashlib.sha256(render(record).encode()).hexdigest(),
                'minimum_any_path':6,'shortest_paths':len(paths),'cases':cases,'front':base['front'],
                'witnesses':base['witnesses'],'potential_cap':cap,'checked_projection_heights':checked,
                'scope':'Finite lemmas plus analytic row-clamping extension; see docs/studies/frozenlake/frozenlake-width5-family.md'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);args=parser.parse_args()
    result=certificate();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print([(c['name'],c['potential'][label(grid(5,5,1)['start'])]) for c in result['cases']])

if __name__=='__main__':main()
