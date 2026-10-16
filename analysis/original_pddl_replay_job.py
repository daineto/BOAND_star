"""Replay BOAND state/action exports directly against original PDDL outcomes.

Exported states may omit grounded-irrelevant facts. Their observed vocabulary
selects actions; all original facts still govern applicability, effects and goals.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import re
import resource
from pddl import parse_domain,parse_problem
from pddl.logic.predicates import Predicate
from .prp_replay import OriginalTask,ground,changed_predicates
from .validate_policies import parse_policy
from .frozenlake_tradeoffs import evaluate


def replay(request):
    task=OriginalTask.__new__(OriginalTask)
    task.domain=parse_domain(request['domain_path']);task.problem=parse_problem(request['problem_path'])
    if task.domain.derived_predicates:raise ValueError('Axioms unsupported')
    task.actions={a.name.lower():a for a in task.domain.actions}
    dynamic=set().union(*(changed_predicates(a.effect) for a in task.domain.actions))
    if any(not isinstance(f,Predicate) for f in task.problem.init):raise ValueError('Expected positive init')
    facts={ground(f,{}) for f in task.problem.init}
    task.static=frozenset(f for f in facts if f[0] not in dynamic)
    initial=frozenset(f for f in facts if f[0] in dynamic)
    predicates={p.name.lower() for p in task.domain.predicates}
    results=[]
    for filename,expected in request['policies']:
        strategy=parse_policy(filename);vocabulary=set().union(*strategy) if strategy else set()
        observed={}
        for text in vocabulary:
            match=re.fullmatch(r'\(([^\s()]+)(?:\s+([^()]+))?\)',text)
            if not match:raise ValueError(f'Invalid exported fact: {text}')
            name=match[1].lower();terms=tuple((match[2] or '').lower().split())
            if name in predicates:observed[text]=(True,(name,terms))
            elif name.startswith('not_') and name[4:] in predicates:observed[text]=(False,(name[4:],terms))
            else:raise ValueError(f'Unknown exported predicate: {name}')
        def key(state):
            return frozenset(text for text,(positive,fact) in observed.items()
                             if ((fact in state or fact in task.static)==positive))
        root=None if task.holds(task.problem.goal,initial,{}) else initial
        graph={None:()};pending=deque([initial]) if root is not None else deque();seen={initial}
        while pending:
            state=pending.popleft()
            selected=strategy.get(key(state))
            if selected is None:raise ValueError('Reachable nongoal lacks an exported action')
            action,binding=task.bound_action(selected.strip('()'))
            if not task.holds(action.precondition,state,binding):raise ValueError(f'Inapplicable action: {selected}')
            outcomes=set()
            for adds,deletes in task.effects(action.effect,state,binding):
                child=(state-deletes)|adds
                if task.holds(task.problem.goal,child,{}):outcomes.add(None)
                else:
                    outcomes.add(child)
                    if child not in seen:seen.add(child);pending.append(child)
            graph[state]=tuple(outcomes)
        costs=evaluate(graph,root,None)
        if costs is None:raise ValueError('Policy has an improper reachable region')
        best,worst=costs;actual=[best,999999 if worst==float('inf') else worst]
        if actual!=expected:raise ValueError(f'{filename}: {actual} != {expected}')
        results.append({'policy':filename,'best':actual[0],'worst':actual[1],'reachable_states':len(graph)})
    return {'status':'valid','policies':results,'method':'Original PDDL, observed export vocabulary, full-state outcome replay'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('request',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args();request=json.loads(args.request.read_text());resource.setrlimit(resource.RLIMIT_AS,(request['memory_kb']*1024,)*2)
    try:result=replay(request)
    except Exception as error:result={'status':'invalid','error':f'{type(error).__name__}: {error}'}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    if result['status']!='valid':raise SystemExit(1)


if __name__=='__main__':main()
