"""Exact stationary-policy fronts via favorable paths and minimax reachability.

For each best-cost budget, enumerate simple favorable paths within that budget.
Fix each path's action choices, then minimize worst cost over every remaining
stationary choice. Every finite policy has a simple shortest path, so this
covers ALL finite policies. Cyclic policies contribute at most their minimum
proper best cost paired with infinity. Bounds raise rather than publish a
partial front. This is an independent diagnostic, not BOAND* search.
"""
from collections import deque
import math
import time
from .frozenlake_tradeoffs import evaluate
from .reachable_policy_oracle import minimum_proper_best


def minimax(actions, goal):
    """Minimum finite worst distances and a stationary witness; unit costs."""
    distance={goal:0};graph={goal:()}
    while True:
        changed=False
        for s,options in actions.items():
            if s==goal:continue
            available=[outs for outs in options if outs and all(t in distance for t in outs)]
            if available:
                chosen=min(available,key=lambda outs: max(distance[t] for t in outs))
                value=1+max(distance[t] for t in chosen)
                if s not in distance or value<distance[s]:
                    distance[s]=value;graph[s]=tuple(chosen);changed=True
        if not changed:return distance,graph


def front(actions,initial,goal,*,seconds=20,max_nodes=1000000):
    if (isinstance(seconds,bool) or not isinstance(seconds,(int,float)) or not math.isfinite(seconds) or seconds<=0
            or isinstance(max_nodes,bool) or not isinstance(max_nodes,int) or max_nodes<1):
        raise ValueError('Positive finite time and integer node limits required')
    if any(not outs for options in actions.values() for outs in options):raise ValueError('Empty outcomes are invalid')
    started=time.monotonic();nodes=0
    minimum=minimum_proper_best(actions,initial,goal)
    if minimum is None:return {'front':[],'checks':[],'witnesses':[],'nodes':0}
    distance,unrestricted=minimax(actions,goal)
    if initial not in distance:return {'front':[(minimum,float('inf'))],'checks':[],'witnesses':[],'nodes':0}
    optimum=distance[initial];upper=evaluate(unrestricted,initial,goal)[0]
    reverse={}
    for s,options in actions.items():
        if s==goal:continue
        for outs in options:
            for t in outs:reverse.setdefault(t,set()).add(s)
    lower={goal:0};queue=deque([goal])
    while queue:
        s=queue.popleft()
        for t in reverse.get(s,()):
            if t not in lower:lower[t]=lower[s]+1;queue.append(t)
    pairs={(minimum,float('inf'))};checks=[];witnesses=[]
    def reachable(graph):
        seen={initial};q=deque([initial])
        while q:
            for t in graph[q.popleft()]:
                if t not in seen:seen.add(t);q.append(t)
        return {s:graph[s] for s in seen}
    for budget in range(minimum,upper+1):
        incumbent=None;chosen={};seen={initial}
        def visit(s,depth):
            nonlocal nodes,incumbent
            nodes+=1
            if nodes>max_nodes or time.monotonic()-started>seconds:
                raise RuntimeError('Independent favorable-path oracle limit exceeded; front unknown')
            if depth+lower.get(s,float('inf'))>budget:return
            restricted={**actions,**{u:(outs,) for u,outs in chosen.items()}}
            distances,graph=minimax(restricted,goal)
            if initial not in distances:return
            if incumbent is not None and distances[initial]>=incumbent['costs'][1]:return
            if s==goal:
                pair=evaluate(graph,initial,goal)
                if pair is None or pair[0]>budget or pair[1]!=distances[initial]:raise AssertionError('Invalid minimax witness')
                incumbent={'costs':pair,'graph':reachable(graph)};return
            for outcomes in actions.get(s,()):
                chosen[s]=outcomes
                for target in outcomes:
                    if target not in seen:
                        seen.add(target);visit(target,depth+1);seen.remove(target)
                        if incumbent is not None and incumbent['costs'][1]==optimum:
                            chosen.pop(s);return
                chosen.pop(s)
        visit(initial,0)
        checks.append({'best_bound':budget,'minimum_worst':incumbent['costs'][1] if incumbent else None})
        if incumbent:
            pairs.add(incumbent['costs']);witnesses.append(incumbent)
            if incumbent['costs'][1]==optimum:break
    else:raise AssertionError('Unrestricted witness must be attainable')
    nondominated=sorted(p for p in pairs if not any(q!=p and q[0]<=p[0] and q[1]<=p[1] for q in pairs))
    return {'front':nondominated,'minimum_proper_best':minimum,'global_minimum_worst':optimum,'checks':checks,
            'witnesses':witnesses,'nodes':nodes,'seconds':time.monotonic()-started}
