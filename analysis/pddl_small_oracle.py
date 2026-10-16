"""Bounded original-PDDL reachability graph and independent policy-front oracle.

Small diagnostics only: enumerates typed action bindings, no planner grounder.
Supports the positive initial facts and flat types used by screened ICAPS domains.
"""
import itertools
import math
import time
from pddl import parse_domain,parse_problem
from pddl.logic.predicates import Predicate
from pddl.logic.base import And,Not
from .prp_replay import OriginalTask,ground,changed_predicates
from .finite_policy_oracle import front


def graph(domain,problem,seconds=5,max_states=2000,max_bindings=100000):
    if not math.isfinite(seconds) or seconds<=0 or any(isinstance(v,bool) or not isinstance(v,int) or v<1 for v in (max_states,max_bindings)):
        raise ValueError("Positive finite time and integer graph bounds required")
    started=time.monotonic()
    task=OriginalTask.__new__(OriginalTask)
    task.domain=parse_domain(str(domain));task.problem=parse_problem(str(problem))
    if task.domain.derived_predicates:raise ValueError('Axioms unsupported')
    if any(parent is not None for parent in task.domain.types.values()):raise ValueError('Only flat types supported')
    dynamic=set().union(*(changed_predicates(a.effect) for a in task.domain.actions))
    if any(not isinstance(f,Predicate) for f in task.problem.init):raise ValueError('Expected positive init')
    facts={ground(f,{}) for f in task.problem.init}
    task.static=frozenset(f for f in facts if f[0] not in dynamic)
    initial=frozenset(f for f in facts if f[0] in dynamic)
    objects=sorted([*task.problem.objects,*task.domain.constants],key=lambda o:o.name)
    bindings=[];count=0
    def static_ok(condition,binding):
        if isinstance(condition,And):return all(static_ok(c,binding) for c in condition.operands)
        atom=condition.argument if isinstance(condition,Not) else condition
        if isinstance(atom,Predicate) and atom.name.lower() not in dynamic:
            return task.holds(condition,frozenset(),binding)
        return True
    for action in sorted(task.domain.actions,key=lambda a:a.name):
        choices=[[o for o in objects if not p.type_tags or p.type_tags & o.type_tags] for p in action.parameters]
        for args in itertools.product(*choices):
            count+=1
            if count>max_bindings or time.monotonic()-started>seconds:raise RuntimeError('Ground binding bound')
            binding={p.name:o.name for p,o in zip(action.parameters,args)}
            if static_ok(action.precondition,binding):
                bindings.append((action,binding,' '.join([action.name,*[o.name for o in args]])))
    goal=-1
    if task.holds(task.problem.goal,initial,{}):return {goal:[]},goal,goal,{}, {'states':1,'bindings':len(bindings)}
    states=[initial];ids={initial:0};actions={goal:[]};names={}
    for state in states:
        if len(states)>max_states or time.monotonic()-started>seconds:raise RuntimeError('Reachability bound')
        choices=[];selected=[]
        for action,binding,name in bindings:
            if not task.holds(action.precondition,state,binding):continue
            outcomes=set()
            for adds,deletes in task.effects(action.effect,state,binding):
                child=(state-deletes)|adds
                if task.holds(task.problem.goal,child,{}):outcomes.add(goal)
                else:
                    if child not in ids:ids[child]=len(states);states.append(child)
                    outcomes.add(ids[child])
            choices.append(tuple(sorted(outcomes)));selected.append(name)
        actions[ids[state]]=choices;names[ids[state]]=selected
    return actions,0,goal,names,{'states':len(states)+1,'bindings':len(bindings),'seconds':time.monotonic()-started}


def solve(domain,problem,seconds=5,max_states=2000,max_nodes=100000):
    actions,initial,goal,names,counts=graph(domain,problem,seconds=seconds,max_states=max_states)
    result=front(actions,initial,goal,seconds=seconds,max_nodes=max_nodes)
    return {'front':result['front'],'graph':counts,'oracle_nodes':result['nodes'],
            'actions':actions,'action_names':names,'initial':initial,'goal':goal,'witnesses':result['witnesses']}
