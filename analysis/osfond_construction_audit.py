"""Check every grounded outcome across reference and OS construction paths."""
from collections import defaultdict
from planner.backends.grounding import ground_compiled_pddl
from planner.costs import action_name
from planner.osfond.parsing import load_pddl_task
from planner.reference_pddl import parse
from pathlib import Path


def compare(original_domain, original_problem, soft_domain, soft_problem):
    reference = ground_compiled_pddl(original_domain,original_problem,direct=True)
    soft,_ = load_pddl_task(soft_domain,soft_problem,backend='downward-direct')
    identities = {f for f in soft.original.facts if f.startswith('(osfond-adapter-identity')}
    predicates = {p[0] for s in parse(Path(original_domain).read_text())[1:]
                  if s[0] == ':predicates' for p in s[1:]}
    required = set().union(*(op.preconditions for op in reference.operators),
                           *(op.preconditions for op in soft.original.operators)) - identities
    # Softening negative goals can remove a complement used only by the old
    # hard-goal test. Preserve every original effect and every precondition;
    # ignore only generated effects unused by the transition relation.
    def effects(facts):
        return frozenset(f for f in facts-identities if f in required or f[1:-1].split()[0] in predicates)
    def signatures(task):
        groups = defaultdict(set)
        for op in task.operators:
            groups[action_name(op.name)].add((op.preconditions-identities,
                effects(op.add_effects),effects(op.del_effects)))
        return dict(groups)
    left,right = signatures(reference),signatures(soft.original)
    if left != right:
        raise ValueError('Grounded original action/outcome signatures changed')
    involved = required | effects(set().union(*(op.add_effects|op.del_effects for op in reference.operators)))
    if reference.initial_state & involved != soft.initial_state & involved:
        raise ValueError('Initial transition state changed')
    if any(soft.original.execution_cost(name) != 1 for name in left):
        raise ValueError('Original action unit cost changed')
    return dict(actions=len(left),distinct_outcome_signatures=sum(map(len,left.values())))
