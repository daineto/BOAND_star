"""Versioned Katz-style utility construction on original FOND facts."""
import hashlib
import random

from planner.reference_pddl import parse
from .parsing import expression_text

VERSION = 'fond-katz-construction-v1'


def goal_literals(expr):
    if not expr or expr[0] == 'and':
        return [v for part in expr[1:] for v in goal_literals(part)]
    atom = expr[1] if expr[0] == 'not' else expr
    if not atom or any(not isinstance(t, str) or t.startswith('?') for t in atom):
        raise ValueError('Construction requires ground conjunctive goal literals')
    return [expression_text(expr)]


def utility_assignment(goals, candidates, identity, seed):
    """Exactly floor(5% of eligible non-goal dynamic atoms), no forced minimum."""
    goals = sorted(set(goals))
    goal_atoms = {g[5:-1] if g.startswith('(not ') else g for g in goals}
    pool = sorted(set(candidates) - goal_atoms)
    def rng(stream):
        key = f'{VERSION}|{identity}|{seed}|{stream}'.encode()
        return random.Random(int.from_bytes(hashlib.sha256(key).digest(), 'big'))
    chosen = sorted(rng('facts').sample(pool, len(pool)//20))
    weights = rng('weights')
    utilities = {fact: weights.randint(1, 5) for fact in chosen}
    utilities.update(dict.fromkeys(goals, 10))
    return utilities, dict(version=VERSION, seed=seed, identity=identity,
                          eligible_count=len(pool), sampled_count=len(chosen),
                          eligible_sha256=hashlib.sha256('\n'.join(pool).encode()).hexdigest(),
                          selected_non_goal_facts=chosen, original_goal_literals=goals)


def nondeterministic_domain(prepared_domain, mapping, inequality_predicate=None):
    """Reassemble all prepared outcomes into their original action choices."""
    domain = parse(prepared_domain)
    names = {m['deterministic_action']: m['original_action'] for m in mapping}
    output, grouped = ['define'], {}
    for section in domain[1:]:
        if section[0] != ':action':
            if section[0] == ':requirements':
                section = section + [':non-deterministic']
            if section[0] == ':predicates' and inequality_predicate:
                # The PDDL frontend rejects explicitly typed root-object
                # arguments when object is implicit in the type declaration.
                # Untyped arguments denote the same universal object type.
                section = [section[0], *[p[:-2] if p[0] == inequality_predicate
                                        and p[-2:] == ['-', 'object'] else p for p in section[1:]]]
            output.append(section)
            continue
        name = names[section[1]]
        fields = dict(zip(section[2::2], section[3::2]))
        base = {k:v for k,v in fields.items() if k != ':effect'}
        if name not in grouped:
            grouped[name] = (base, [])
        if grouped[name][0] != base:
            raise ValueError('Prepared outcomes have unequal parameters/preconditions')
        grouped[name][1].append(fields[':effect'])
    if len(names) != sum(len(effects) for _,effects in grouped.values()):
        raise ValueError('Prepared outcome mapping mismatch')
    order = {'domain':0, ':requirements':1, ':types':2, ':constants':3, ':predicates':4}
    output[1:] = sorted(output[1:], key=lambda s:order[s[0]])
    for name,(base,effects) in grouped.items():
        effect = effects[0] if len(effects) == 1 else ['oneof', *effects]
        output.append([':action', name, *[x for item in base.items() for x in item], ':effect', effect])
    return expression_text(output)+'\n'


def oversubscription_problem(prepared_problem, utilities, name):
    problem = parse(prepared_problem)
    output = ['define']
    for section in problem[1:]:
        if section[0] == 'problem':
            section = ['problem', name]
        elif section[0] == ':goal':
            section = [':goal', ['and']]
        output.append(section)
    output.append([':utility', *[['=', parse(f'(define {fact})')[1], str(value)]
                                for fact,value in sorted(utilities.items())]])
    return expression_text(output)+'\n'
