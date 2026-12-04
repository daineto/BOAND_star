"""Restricted OS/FOND PDDL adapter with explicit costs and grounded utilities.

Only scalar total-cost increments are removed from the Boolean transition
model, after proving all outcomes of each lifted action share one positive
constant. Numeric preconditions, conditional effects, other fluents, nonzero
initial cost and original hard goals are explicitly unsupported.
"""
from fractions import Fraction
from io import StringIO
import hashlib
import os
from pathlib import Path
import tempfile

from pyperplan.pddl.lisp_parser import parse_nested_list
from pyperplan.pddl.errors import ParseError
from planner.costs import WeightedTask, action_name, nonnegative_cost, positive_cost
from .task import OSFONDTask, UtilityVariable


def expression_text(expr):
    return '(' + ' '.join(map(expression_text, expr)) + ')' if isinstance(expr, list) else expr


def number(token, *, positive=False):
    if not isinstance(token, str):
        raise ValueError('Expected a constant numeric literal')
    try:
        value = Fraction(token)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f'Invalid numeric literal: {token}') from error
    return positive_cost(value) if positive else nonnegative_cost(value)


def literal(expr):
    negative = isinstance(expr, list) and expr and expr[0] == 'not'
    if negative:
        if len(expr) != 2:
            raise ValueError('Malformed negative literal')
        expr = expr[1]
    if (not isinstance(expr, list) or not expr or
            any(not isinstance(token, str) for token in expr) or
            expr[0] in ('=', 'total-cost', 'increase', 'decrease', 'assign') or
            any(token.startswith('?') for token in expr)):
        raise ValueError('Expected a grounded Boolean literal')
    return expression_text(expr), negative


def boolean_condition(expr):
    if not isinstance(expr, list):
        raise ValueError('Expected a Boolean condition')
    if expr and expr[0] == 'and':
        for part in expr[1:]:
            boolean_condition(part)
    elif expr:
        atom = expr[1] if expr[0] == 'not' and len(expr) == 2 else expr
        if (not isinstance(atom, list) or not atom or atom[0] in
                ('=', '>', '<', '>=', '<=', 'total-cost', 'or', 'forall', 'exists', 'imply') or
                any(not isinstance(token, str) for token in atom)):
            raise ValueError('Only conjunctive Boolean literal conditions are supported')


def strip_effect(expr):
    """Return Boolean effect, possible path costs, and cost-syntax presence."""
    if not isinstance(expr, list):
        raise ValueError('Expected an effect expression')
    if not expr:
        return ['and'], {0}, False
    head = expr[0]
    if head == 'increase':
        if len(expr) != 3 or expr[1] != ['total-cost']:
            raise ValueError('Only constant total-cost increments are supported')
        return ['and'], {number(expr[2])}, True
    if head in ('and', 'oneof'):
        if head == 'oneof' and len(expr) < 2:
            raise ValueError('A nondeterministic action must have outcomes')
        parts, costs, numeric = [], {0}, False
        alternatives = set()
        for part in expr[1:]:
            stripped, values, found = strip_effect(part)
            parts.append(stripped)
            numeric |= found
            if head == 'and':
                costs = {left + right for left in costs for right in values}
            else:
                alternatives.update(values)
        return [head, *parts], costs if head == 'and' else alternatives, numeric
    if head in ('when', 'forall', 'decrease', 'assign', 'scale-up', 'scale-down'):
        raise ValueError('Conditional/quantified effects and numeric updates are unsupported')
    boolean_condition(expr)
    return expr, {0}, False


def named_objects(section):
    names, i = set(), 1
    while i < len(section):
        if section[i] == '-':
            i += 2
        else:
            if not isinstance(section[i], str):
                raise ValueError('Unsupported object declaration')
            names.add(section[i]); i += 1
    return names


def prepare(domain_text, problem_text):
    """Return stripped PDDL, lifted costs, utility variables and optional bound."""
    try:
        domain = parse_nested_list(StringIO(domain_text))
        problem = parse_nested_list(StringIO(problem_text))
    except ParseError as error:
        raise ValueError(f'Malformed PDDL: {error}') from error
    if not domain or domain[0] != 'define' or not problem or problem[0] != 'define':
        raise ValueError('Expected PDDL define forms')
    stripped_domain, lifted, numeric_mode = ['define'], {}, False
    predicates, objects = {}, set()
    for section in domain[1:]:
        if not isinstance(section, list) or not section:
            raise ValueError('Malformed domain section')
        if section[0] == ':functions':
            if [x for x in section[1:] if isinstance(x, list)] != [['total-cost']]:
                raise ValueError('Only the scalar total-cost fluent is supported')
            if any(x not in ('-', 'number') for x in section[1:] if isinstance(x, str)):
                raise ValueError('Unsupported numeric function declaration')
            numeric_mode = True
            continue
        if section[0] == ':predicates':
            if any(not isinstance(p, list) or not p or any(not isinstance(t, str) for t in p)
                   for p in section[1:]):
                raise ValueError('Malformed predicate declaration')
            predicates = {p[0]: sum(t.startswith('?') for t in p[1:]) for p in section[1:]}
        if section[0] == ':constants':
            objects.update(named_objects(section))
        if section[0] == ':requirements':
            numeric_mode |= ':action-costs' in section
            section = [x for x in section if x not in (':action-costs', ':fluents', ':numeric-fluents')]
            if len(section) == 1:
                continue
        if section[0] == ':derived':
            raise ValueError('Derived predicates are unsupported')
        if section[0] == ':action':
            name = section[1]
            if name in lifted or '_detdup_' in name or (len(section)-2) % 2:
                raise ValueError('Invalid or duplicate original action name/fields')
            fields = dict(zip(section[2::2], section[3::2]))
            if len(fields) != (len(section)-2)//2 or set(fields) - {':parameters', ':precondition', ':effect'}:
                raise ValueError('Unsupported or duplicate action fields')
            boolean_condition(fields.get(':precondition', ['and']))
            effect, costs, numeric = strip_effect(fields.get(':effect', ['and']))
            if len(costs) != 1:
                raise ValueError('Outcome-dependent costs violate the original-action cost model')
            numeric_mode |= numeric
            lifted[name] = next(iter(costs))
            fields[':effect'] = effect
            section = [':action', name, *[x for item in fields.items() for x in item]]
        stripped_domain.append(section)

    stripped_problem, assignments, bound = ['define'], {}, None
    original_initial = set()
    seen = set()
    for section in problem[1:]:
        head = section[0]
        if head in seen:
            raise ValueError(f'Duplicate problem section: {head}')
        seen.add(head)
        if head == ':objects':
            objects.update(named_objects(section))
        if head == ':bound':
            if len(section) != 2:
                raise ValueError('Expected a scalar :bound')
            bound = number(section[1])
            continue
        if head == ':utility':
            for entry in section[1:]:
                if not isinstance(entry, list) or len(entry) != 3 or entry[0] != '=':
                    raise ValueError('Utility syntax is (= (ground literal) value)')
                fact, negative = literal(entry[1])
                key = fact, negative
                if key in assignments:
                    raise ValueError('Duplicate utility assignment')
                assignments[key] = number(entry[2])
            continue
        if head == ':metric':
            if section != [':metric', 'minimize', ['total-cost']]:
                raise ValueError('Only the total-cost metric is supported')
            numeric_mode = True
            continue
        if head == ':goal':
            if section[1:] not in ([['and']], [[]]):
                raise ValueError('OS/FOND PDDL input must not specify an original hard goal')
        if head == ':init':
            initial = [':init']
            for entry in section[1:]:
                if isinstance(entry, list) and entry and entry[0] == '=':
                    if len(entry) != 3 or entry[1] != ['total-cost'] or number(entry[2]) != 0:
                        raise ValueError('Only zero initial accumulated total-cost is supported')
                    numeric_mode = True
                    continue
                fact, negative = literal(entry)
                if negative:
                    raise ValueError('Use closed-world absence for false initial facts')
                original_initial.add(fact)
                initial.append(entry)
            section = initial
        stripped_problem.append(section)
    if ':goal' not in seen:
        stripped_problem.append([':goal', ['and']])
    if numeric_mode:
        lifted = {name: positive_cost(cost) for name, cost in lifted.items()}
    else:
        lifted = dict.fromkeys(lifted, 1)

    facts = {fact for fact, _ in assignments}
    for fact in facts:
        tokens = parse_nested_list(StringIO(fact))
        if (tokens[0] not in predicates or len(tokens)-1 != predicates[tokens[0]] or
                not set(tokens[1:]) <= objects):
            raise ValueError(f'Utility literal is not a declared grounded atom: {fact}')
    variables = [UtilityVariable.boolean(fact, assignments.get((fact, False), 0),
                                         assignments.get((fact, True), 0)) for fact in sorted(facts)]
    # The pinned PDDL frontend ambiguously parses empty (and) as a predicate.
    # A fresh immutable true atom represents the parser-only goal and no-ops.
    # It never changes original utility or transition choices.
    identity = 'osfond-adapter-identity'
    while identity in predicates:
        identity += '-fresh'
    def normalize_empty(expr):
        if expr in ([], ['and']):
            return [identity]
        return [normalize_empty(x) if isinstance(x, list) else x for x in expr]
    declaration = next((s for s in stripped_domain[1:] if s[0] == ':predicates'), None)
    if declaration is None:
        position = next((i for i, s in enumerate(stripped_domain[1:], 1) if s[0] == ':action'),
                        len(stripped_domain))
        stripped_domain.insert(position, [':predicates', [identity]])
    else:
        declaration.append([identity])
    for section in stripped_domain[1:]:
        if section[0] == ':action':
            for key in (':precondition', ':effect'):
                if key in section:
                    i = section.index(key) + 1
                    section[i] = normalize_empty(section[i])
    for section in stripped_problem[1:]:
        if section[0] == ':goal':
            section[1] = [identity]
        if section[0] == ':init':
            section.append([identity])
    if ':init' not in seen:
        stripped_problem.insert(-1, [':init', [identity]])
    original_initial.add(f'({identity})')
    return (expression_text(stripped_domain), expression_text(stripped_problem), lifted,
            variables, bound, original_initial)


def load_pddl_task(domain_file, problem_file, *, backend='pyperplan'):
    """Ground stripped Boolean PDDL, preserving static utility facts.

    Grounding uses temporary cwd because the existing determinization helpers
    write auxiliary files. Use separate processes for concurrent parser calls.
    downward-direct selects the pinned *grounder*, not a unit native heuristic.
    """
    if backend not in ('pyperplan', 'downward-direct'):
        raise ValueError('OS/FOND grounding supports pyperplan or downward-direct only')
    payloads = [Path(p).read_bytes() for p in (domain_file, problem_file)]
    texts = [payload.decode('utf-8') for payload in payloads]
    domain, problem, lifted, variables, bound, initial = prepare(*texts)
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='osfond-ground-') as tmp:
        try:
            os.chdir(tmp)
            Path('domain.pddl').write_text(domain)
            Path('problem.pddl').write_text(problem)
            from pddl import parse_domain, parse_problem
            d, p = parse_domain('domain.pddl'), parse_problem('problem.pddl')
            if backend == 'downward-direct':
                from planner.backends.grounding import get_direct_determinization
                grounded = get_direct_determinization(d, p)
            else:
                from planner.preprocessing import compile_alloutcome_pddl
                from pyperplan.pddl.parser import Parser
                from pyperplan.grounding import ground
                df, pf = compile_alloutcome_pddl(d, p)
                parser = Parser(df, pf)
                grounded = ground(parser.parse_problem(parser.parse_domain()), False, False)
        finally:
            os.chdir(cwd)
    # Grounders may omit static facts. Original true constants must remain true,
    # particularly when only utility mentions them. They have no changing effects.
    grounded.initial_state = frozenset(grounded.initial_state) | initial
    grounded.facts = frozenset(grounded.facts) | initial | {v.name for v in variables}
    costs = {}
    for op in grounded.operators:
        name = action_name(op.name)
        schema = name.strip('()').split()[0]
        if schema not in lifted:
            raise ValueError(f'Grounder changed original action identity: {name}')
        costs[name] = lifted[schema]
    task = OSFONDTask(WeightedTask(grounded, costs), variables)
    task.input_provenance = {'adapter': 'osfond-pddl-v1', 'grounder': backend,
                             'domain_sha256': hashlib.sha256(payloads[0]).hexdigest(),
                             'problem_sha256': hashlib.sha256(payloads[1]).hexdigest()}
    if hasattr(grounded, 'translation_provenance'):
        task.input_provenance['translation'] = grounded.translation_provenance
    return task, bound
