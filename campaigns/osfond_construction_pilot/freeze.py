"""Freeze utility assignments and budgets before inspecting OS search results."""
from fractions import Fraction
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

from planner.backends.grounding import ground_compiled_pddl, translator_provenance
from planner.osfond.construction import (goal_literals, nondeterministic_domain,
                                       oversubscription_problem, utility_assignment)
from planner.reference_pddl import parse

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT/'benchmarks/osfond/construction_pilot_v1'
REFERENCE = ROOT/'runs/osfond_reference_pilot/2026-12-06T14-17-47Z-6f602885'
MULTIPLIERS = ('1/2', '1', '3/2', '2', '3', '4')
ABSOLUTE = (0, 1, 2, 4, 8, 16)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def budgets(cost, sensitivity=False):
    labels = ('1', '3') if sensitivity else MULTIPLIERS
    pairs = [(int(Fraction(label)*cost), label) for label in labels] if cost else [
        (b, f'absolute:{b}') for b in ((1, 8) if sensitivity else ABSOLUTE)]
    result = {}
    for budget,label in pairs:
        result.setdefault(budget, []).append(label)
    return [dict(budget=b, labels=labels) for b,labels in result.items()]


def freeze(target=TARGET):
    if target.exists():
        raise ValueError('Refusing to overwrite a frozen construction')
    selection_path = ROOT/'benchmarks/osfond/reference_pilot_v1/selection.json'
    selection = json.loads(selection_path.read_text())
    report = json.loads((REFERENCE/'report.json').read_text())
    families = sorted(selection['domains'])
    rows = []
    for original in selection['instances']:
        family, instance = original['domain'], original['instance']
        for key in ('domain', 'problem', 'reference_domain', 'reference_problem'):
            if sha(ROOT/original[key+'_path']) != original[key+'_sha256']:
                raise ValueError('Reference selection input changed')
        d, p = (ROOT/original[k+'_path'] for k in ('reference_domain', 'reference_problem'))
        grounded = ground_compiled_pddl(d, p, direct=True)
        declarations = next(s for s in parse((ROOT/original['domain_path']).read_text())[1:]
                            if s[0] == ':predicates')
        predicates = {s[0] for s in declarations[1:]}
        dynamic = {f for op in grounded.operators for f in op.add_effects | op.del_effects
                   if f[1:-1].split()[0] in predicates}
        goal = next(s[1] for s in parse(p.read_text())[1:] if s[0] == ':goal')
        goals = goal_literals(goal)
        domain = nondeterministic_domain(d.read_text(), original['preparation']['outcomes'],
                                         original['preparation']['inequality_predicate'])
        det = next(pair['deterministic'] for pair in report['pairs']
                   if pair['domain'] == family and pair['instance'] == instance)
        cost = det['cost'] if det['available'] else None
        anchor = dict(kind='optimal-classical' if cost else 'zero-control' if cost == 0 else 'unresolved-control',
                      cost=cost, report_path=str((REFERENCE/'report.json').relative_to(ROOT)),
                      report_sha256=sha(REFERENCE/'report.json'))
        sensitive = original['selection_role'] == ('smallest' if families.index(family)%2 == 0 else 'upper-median')
        base_utilities = None
        for seed in ((0, 1) if sensitive else (0,)):
            utilities, details = utility_assignment(goals, dynamic, f'{family}/{instance}', seed)
            problem = oversubscription_problem(p.read_text(), utilities, f'{family}-{instance}-seed{seed}')
            base = target/family
            files = {'domain': (base/f'domain-{hashlib.sha256(domain.encode()).hexdigest()[:16]}.pddl', domain),
                     'problem': (base/'instances'/f'{instance}-seed{seed}.pddl', problem)}
            row = dict(domain=family, instance=instance, seed=seed,
                       profile='primary' if seed == 0 else 'sensitivity',
                       source_selection_role=original['selection_role'],
                       reference=anchor, budgets=budgets(cost, seed == 1),
                       utilities=utilities, assignment=details,
                       initial_utility=sum(value for fact,value in utilities.items()
                           if (fact[5:-1] not in grounded.initial_state if fact.startswith('(not ')
                               else fact in grounded.initial_state)),
                       maximum_utility=sum(utilities.values()),
                       identical_to_primary=seed == 1 and utilities == base_utilities,
                       original_domain_sha256=original['domain_sha256'],
                       original_problem_sha256=original['problem_sha256'])
            if seed == 0:
                base_utilities = utilities
            for key,(path,text) in files.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists() and path.read_text() != text:
                    raise ValueError('Conflicting shared domain')
                path.write_text(text)
                row[key+'_path'] = str(path.relative_to(ROOT));row[key+'_sha256'] = sha(path)
            metadata = base/'metadata'/f'{instance}-seed{seed}.json'
            metadata.parent.mkdir(parents=True, exist_ok=True)
            metadata.write_text(json.dumps(row, indent=2)+'\n')
            rows.append(row)
    manifest = dict(schema_version=1, campaign='osfond_construction_pilot', version='1',
                    generation_python=sys.version,
                    generation_packages={p:importlib.metadata.version(p) for p in ('pddl','pyperplan','networkx')},
                    supplemental_reference_attempt={
                        'path':'outputs/osfond-construction-pilot/zenotravel-p8-reference',
                        'execution_sha256':sha(ROOT/'outputs/osfond-construction-pilot/zenotravel-p8-reference/execution.json'),
                        'request_sha256':sha(ROOT/'outputs/osfond-construction-pilot/zenotravel-p8-reference/request.json'),
                        'worker_sha256':sha(ROOT/'planner/classical_reference_worker.py'),
                        'outcome':'timeout-without-reference', 'timeout_seconds':60, 'memory_kb':6000000},
                    selection_sha256=sha(selection_path), reference_report_sha256=sha(REFERENCE/'report.json'),
                    source_reference_run=str(REFERENCE.relative_to(ROOT)),
                    translator=translator_provenance(), utility_seed_primary=0, utility_seed_sensitivity=1,
                    multipliers=MULTIPLIERS, budget_rounding='floor-and-deduplicate',
                    workers=4, memory_kb=6000000, timeout_seconds=30, search_seconds=25,
                    algorithm='joint', heuristic='hmax', utilities='both', grounder='downward-direct',
                    instances=rows)
    (target/'selection.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Frozen assignments:', len(rows), 'primary:', sum(r['seed'] == 0 for r in rows),
          'sensitivity:', sum(r['seed'] == 1 for r in rows))


if __name__ == '__main__':
    freeze()
