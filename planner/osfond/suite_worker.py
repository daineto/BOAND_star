"""Construct one utility task and audit grounded transitions under external limits."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from analysis.osfond_construction_audit import compare
from analysis.osfond_replay import replay_policy
from experiment_support.execution import atomic_json
from planner.backends.grounding import ground_compiled_pddl
from planner.reference_pddl import parse
from .construction import goal_literals,nondeterministic_domain,oversubscription_problem,utility_assignment
from .parsing import load_pddl_task

ROOT=Path(__file__).resolve().parents[2]


def construct(row,output):
    output=Path(output)
    if output.exists():raise ValueError('Construction output already exists')
    output.mkdir(parents=True)
    started=time.monotonic()
    for key in ('domain','problem','reference_domain','reference_problem'):
        if hashlib.sha256((ROOT/row[key+'_path']).read_bytes()).hexdigest()!=row[key+'_sha256']:
            raise ValueError('Frozen source hash changed')
    d,p=(ROOT/row[k+'_path'] for k in ('reference_domain','reference_problem'))
    grounded=ground_compiled_pddl(d,p,direct=True)
    predicates={pred[0] for s in parse((ROOT/row['domain_path']).read_text())[1:] if s[0]==':predicates' for pred in s[1:]}
    dynamic={f for op in grounded.operators for f in op.add_effects|op.del_effects if f[1:-1].split()[0] in predicates}
    goal=next(s[1] for s in parse(p.read_text())[1:] if s[0]==':goal')
    utilities,assignment=utility_assignment(goal_literals(goal),dynamic,f'{row["domain"]}/{row["instance"]}',0)
    domain=nondeterministic_domain(d.read_text(),row['preparation']['outcomes'],row['preparation']['inequality_predicate'])
    problem=oversubscription_problem(p.read_text(),utilities,f'{row["domain"]}-{row["instance"]}-seed0')
    df,pf=output/'domain.pddl',output/'problem.pddl';df.write_text(domain);pf.write_text(problem)
    audit=compare(d,p,df,pf)
    task,bound=load_pddl_task(df,pf,backend='downward-direct')
    stop=replay_policy(task,{})
    if bound is not None or stop[:2]!=(0,0) or stop[2]!=stop[3]:raise ValueError('Invalid stopping policy/template bound')
    initial=sum(value for fact,value in utilities.items() if
        (fact[5:-1] not in grounded.initial_state if fact.startswith('(not ') else fact in grounded.initial_state))
    if initial!=stop[2] or sum(utilities.values())!=task.maximum_utility:
        raise ValueError('Initial/maximum utility disagrees with independent replay')
    record=dict(state='constructed',seed=0,utilities=utilities,assignment=assignment,
        initial_utility=str(initial),maximum_utility=str(task.maximum_utility),transition_audit=audit,
        stop_policy_replayed=True,files={k:hashlib.sha256(path.read_bytes()).hexdigest() for k,path in [('domain',df),('problem',pf)]},
        elapsed_seconds=time.monotonic()-started)
    atomic_json(output/'construction.json',record)
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Choose a fresh construction output directory')
    reserve=bytearray(8*1024*1024)
    try:construct(json.loads(args.source.read_text()),args.output)
    except MemoryError:
        del reserve
        atomic_json(args.output/'construction.json',dict(state='memory-limit'))
    except (ValueError,RuntimeError) as error:
        atomic_json(args.output/'construction.json',dict(state='worker-error',error=f'{type(error).__name__}: {error}'))


if __name__=='__main__':main()
