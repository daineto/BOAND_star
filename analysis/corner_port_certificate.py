"""Checked local bounds and composable witnesses for the ported corner family.

The analytic all-height/stage argument is in docs/studies/frozenlake/frozenlake-corner-ports.md.
All numerical inequalities, policies and interface cuts use original PDDL.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import tempfile
from .serial_tradeoff_oracle import original_actions
from .frozenlake_tradeoffs import evaluate
from experiment_support.benchmark_generators.frozenlake_corner_ports import grid,predicted_front
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render,label


def task(record):
    with tempfile.TemporaryDirectory(prefix='corner-port-certificate-') as tmp:
        p=Path(tmp)/'problem.pddl';p.write_text(render(record));actions=original_actions(DOMAIN,p)
    return actions


def direction(action):return action['action'].split()[0].split('-to-')[0]


def local_direction(x,y,branch,height):
    if (x,y)==(4,height-2):return branch
    if x>=5:return 'left'
    if x==1:return 'up'
    if x==0:return 'down' if y>=2 else 'right'
    if x==2:return 'left' if y==0 else 'down'
    if x==3:return 'left'
    return 'left' if y in (0,height-1) else 'down'


def witness(actions,initial,goal,choices):
    graph={};seen={initial};q=deque([initial])
    while q:
        s=q.popleft()
        if s==goal:graph[s]=();continue
        selected=next(a for a in actions[s] if direction(a)==choices[s]);graph[s]=tuple(selected['outcomes'])
        for t in graph[s]:
            if t not in seen:seen.add(t);q.append(t)
    pair=evaluate(graph,initial,goal)
    if pair is None or pair[1]==float('inf'):raise AssertionError('Witness is not strong')
    return {'costs':pair,'graph':graph}


def cannot_bypass(actions,initial,goal,cut):
    if cut in (initial,goal):return True
    seen={initial};q=deque([initial])
    while q:
        s=q.popleft()
        if s==goal:return False
        for a in actions.get(s,()):
            for t in a['outcomes']:
                if t!=cut and t not in seen:seen.add(t);q.append(t)
    return True


def local_certificate(height):
    r=grid(height);a=task(r);ox,oy=r['room_origins'][0]
    coord=lambda s:tuple(v-o for v,o in zip(map(int,s.split('_')[1:]),(ox,oy)))
    initial,goal=label(r['start']),label(r['goal']);root=label((ox+4,oy+height-2))
    assert cannot_bypass(a,initial,goal,root)
    results=[]
    for branch in ('up','down'):
        def potential(s):
            x,y=coord(s)
            if x>=5:return 2*height+x+(1 if branch=='up' else -1)
            if x==1:return height+2-y
            if x==0:return height+4+y
            if x==2:return height+3+y
            if x==3:return height+4 if y==0 else 2*height+3
            if y==height-1:return 2*height+4
            if y==height-2:return 2*height+(5 if branch=='up' else 3)
            return height+5+y
        potentials={s:potential(s) for s in a};assert potentials[goal]==0
        for s,options in a.items():
            if s==goal:continue
            for action in options:
                if s==root and direction(action)!=branch:continue
                assert potentials[s]<=1+max(potentials[t] for t in action['outcomes'])
        choices={s:local_direction(*coord(s),branch,height) for s in a if s!=goal}
        result=witness(a,initial,goal,choices)
        expected=(7,2*height+8) if branch=='up' else (2*((height+1)//2)+4,2*height+6)
        assert result['costs']==expected
        assert all(potentials[t]<potentials[s] for s,outs in result['graph'].items() for t in outs)
        results.append({'branch':branch,'potentials':potentials,**result})
    return {'height':height,'front':[w['costs'] for w in results],'mandatory_decision':root,'witnesses':results}


def composition_certificate(height,stages):
    r=grid(height,stages);actions=task(r);initial,goal=label(r['start']),label(r['goal']);results=[]
    cuts=[label(p) for p in r['stage_entries']+r['stage_exits']]
    cuts += [label((x+4,y+height-2)) for x,y in r['room_origins']]
    assert all(cannot_bypass(actions,initial,goal,cut) for cut in cuts)
    for safe in range(stages+1):
        choices={}
        for i,(ox,oy) in enumerate(r['room_origins']):
            for x in range(5):
                for y in range(height):
                    if (x,y)!=(0,0) and not (x==3 and 1<=y<height-1):
                        choices[label((ox+x,oy+y))]=local_direction(x,y,'down' if i<safe else 'up',height)
            for x in range(5,8):choices[label((ox+x,oy+height-2))]='left'
            for y in range(height,height+3):choices[label((ox+1,oy+y))]='up'
            if i:
                previous=r['stage_exits'][i-1];entry=r['stage_entries'][i]
                for x in range(entry[0]+1,previous[0]+1):choices[label((x,previous[1]))]='left'
                for y in range(entry[1]+1,previous[1]+1):choices[label((entry[0],y))]='down'
        result=witness(actions,initial,goal,choices)
        assert list(result['costs'])==predicted_front(height,stages)[safe]
        results.append(result)
    return {'height':height,'stages':stages,'front':[r['costs'] for r in results],
            'mandatory_cuts':cuts,'witnesses':results,'domain_sha256':hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
            'problem_sha256':hashlib.sha256(render(r).encode()).hexdigest()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);args=parser.parse_args()
    local=[local_certificate(h) for h in (4,5,6,7,8,9,12,16,20,40)]
    composed=[composition_certificate(h,k) for h,k in ((4,2),(5,2),(6,2),(4,3))]
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps({'local':local,'composed':composed},indent=2)+'\n')
    print([(r['height'],r['stages'],r['front']) for r in composed])

if __name__=='__main__':main()
