"""Unit-cost hard-goal references: explicit all-outcome STRIPS preparation."""
from io import StringIO
from itertools import product

from pyperplan.pddl.lisp_parser import parse_nested_list
from .osfond.parsing import expression_text


VERSION = 'reference-all-outcomes-v1'


def parse(text):
    tree = parse_nested_list(StringIO(text))
    if not tree or tree[0] != 'define':
        raise ValueError('Expected PDDL define form')
    return tree


def typed(items):
    result, pending, i = [], [], 0
    while i < len(items):
        token = items[i]
        if token == '-':
            if not pending or i + 1 == len(items) or not isinstance(items[i+1], str):
                raise ValueError('Malformed typed list')
            result.extend((name, items[i+1]) for name in pending)
            pending = []; i += 2
        else:
            if not isinstance(token, str):
                raise ValueError('Only simple declared types are supported')
            pending.append(token); i += 1
    return result + [(name, 'object') for name in pending]


def outcomes(effect):
    """Distribute every independent oneof through conjunctions, retaining no-ops."""
    if not effect or effect == ['and']:
        return [[]]
    if effect[0] == 'oneof':
        if len(effect) == 1:
            raise ValueError('Empty oneof')
        return [v for part in effect[1:] for v in outcomes(part)]
    if effect[0] == 'and':
        choices = [outcomes(part) for part in effect[1:]]
        return [[literal for group in choice for literal in group] for choice in product(*choices)]
    atom = effect[1] if effect[0] == 'not' and len(effect) == 2 else effect
    if (not atom or atom[0] in ('when', 'forall', 'exists', '=', 'increase', 'assign') or
            any(not isinstance(t, str) for t in atom)):
        raise ValueError('Reference effects must be Boolean STRIPS/oneof')
    return [[effect]]


def prepare(domain_text, problem_text):
    """Preserve hard goals; compile finite forall and static negative equality.

    No original action or outcome is omitted. Numerical costs/OS annotations,
    disjunction, existential conditions and conditional effects fail explicitly.
    """
    domain, problem = parse(domain_text), parse(problem_text)
    allowed_domain = {'domain', ':requirements', ':types', ':constants', ':predicates', ':action'}
    allowed_problem = {'problem', ':domain', ':objects', ':init', ':goal'}
    if any(s[0] not in allowed_domain for s in domain[1:]):
        raise ValueError('Only original Boolean unit-cost reference domains are supported')
    if any(s[0] not in allowed_problem for s in problem[1:]):
        raise ValueError('Only original hard-goal problems are supported')
    objects, parents = {}, {'object': None}
    for section in domain[1:] + problem[1:]:
        if section[0] == ':types':
            parents.update(typed(section[1:]))
        if section[0] in (':constants', ':objects'):
            for name, kind in typed(section[1:]):
                if name in objects:
                    raise ValueError('Duplicate object or constant')
                objects[name] = kind
    def is_a(kind, wanted):
        seen = set()
        while kind is not None:
            if kind in seen or kind not in parents:
                raise ValueError('Invalid type hierarchy')
            seen.add(kind)
            if kind == wanted:
                return True
            kind = parents[kind]
        return False
    for kind in objects.values():
        is_a(kind, 'object')
    words = set()
    def collect(expr):
        if isinstance(expr, list):
            for part in expr: collect(part)
        else: words.add(expr)
    collect(domain); collect(problem)
    different = 'reference_distinct'
    while different in words:
        different += '_fresh'
    negative_equality, universal = 0, 0
    def condition(expr, env=None):
        nonlocal negative_equality, universal
        env = {} if env is None else env
        if not isinstance(expr, list):
            raise ValueError('Malformed condition')
        if not expr or expr[0] == 'and':
            return ['and', *[condition(part, env) for part in expr[1:]]]
        if expr[0] == 'forall':
            if len(expr) != 3:
                raise ValueError('Malformed forall')
            universal += 1
            variables = typed(expr[1])
            if any(kind not in parents for _, kind in variables):
                raise ValueError('Unknown quantified type')
            pools = [[name for name, kind in objects.items() if is_a(kind, wanted)] for _, wanted in variables]
            return ['and', *[condition(expr[2], dict(env, **dict(zip((v for v, _ in variables), choice))))
                             for choice in product(*pools)]]
        if expr[0] in ('or', 'exists', 'imply', 'when'):
            raise ValueError('Unsupported reference condition')
        if expr[0] == 'not':
            if len(expr) != 2 or not isinstance(expr[1], list):
                raise ValueError('Malformed negation')
            atom = expr[1]
            if atom and atom[0] == '=':
                if len(atom) != 3:
                    raise ValueError('Malformed equality')
                negative_equality += 1
                return [different, *[env.get(t, t) for t in atom[1:]]]
            if not atom or atom[0] in ('and', 'or', 'forall', 'exists'):
                raise ValueError('Only literal negation is supported')
            return ['not', condition(atom, env)]
        if any(not isinstance(t, str) for t in expr):
            raise ValueError('Unsupported nested condition')
        return [env.get(t, t) for t in expr]
    generated = ['define']
    mapping = []
    names = set()
    for section in domain[1:]:
        if section[0] == ':requirements':
            generated.append([':requirements', ':strips', ':typing', ':negative-preconditions', ':equality'])
        elif section[0] == ':action':
            name = section[1]
            if name in names or '_detdup_' in name or (len(section)-2) % 2:
                raise ValueError('Ambiguous original action identity')
            names.add(name)
            fields = dict(zip(section[2::2], section[3::2]))
            if set(fields) - {':parameters', ':precondition', ':effect'}:
                raise ValueError('Unsupported action fields')
            pre = condition(fields.get(':precondition', ['and']))
            alternatives = outcomes(fields.get(':effect', ['and']))
            for i, effect in enumerate(alternatives):
                detname = f'{name}_detdup_{i}'
                generated.append([':action', detname, ':parameters', fields.get(':parameters', []),
                                  ':precondition', pre, ':effect', ['and', *effect]])
                mapping.append({'deterministic_action': detname, 'original_action': name,
                                'outcome_index': i, 'effect': ['and', *effect]})
        else:
            generated.append(section.copy())
    prepared_problem = ['define']
    goal_count = 0
    for section in problem[1:]:
        if section[0] == ':goal':
            goal_count += 1
            prepared_problem.append([':goal', condition(section[1])])
        else:
            prepared_problem.append(section.copy())
    if goal_count != 1:
        raise ValueError('Exactly one original hard goal is required')
    if universal:
        # Unrolled lifted preconditions name problem objects. PDDL requires
        # such symbols to be domain constants; move their declarations intact.
        declarations=next((s[1:] for s in prepared_problem if isinstance(s,list) and s and s[0]==':objects'),[])
        constants=next((s for s in generated if isinstance(s,list) and s and s[0]==':constants'),None)
        if constants is None:
            generated.insert(2,[':constants',*declarations])
        else:
            constants.extend(declarations)
        prepared_problem=[s for s in prepared_problem if not isinstance(s,list) or not s or s[0]!=':objects']
    if negative_equality:
        predicates = next(s for s in generated if isinstance(s, list) and s and s[0] == ':predicates')
        predicates.append([different, '?left', '?right', '-', 'object'])
        initial = next(s for s in prepared_problem if isinstance(s, list) and s and s[0] == ':init')
        initial.extend([different, a, b] for a in sorted(objects) for b in sorted(objects) if a != b)
    metadata = {'version': VERSION, 'unit_cost': 1, 'outcomes': mapping,
                'forall_expansions': universal, 'negative_equality_occurrences': negative_equality,
                'inequality_predicate': different if negative_equality else None}
    return expression_text(generated)+'\n', expression_text(prepared_problem)+'\n', metadata
