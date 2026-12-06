"""Freeze the same primary tasks, deduplicating rounded budget levels."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from .campaign import CAMPAIGN,VERSION,MULTIPLIERS,CONTROL_BUDGETS
ROOT = Path(__file__).resolve().parents[2]


def selection():
    source = ROOT/'benchmarks/osfond/construction_pilot_v1/selection.json'
    data = json.loads(source.read_text())
    rows = []
    for row in data['instances']:
        if row['seed'] != 0:
            continue
        entry = {k:row[k] for k in ('domain','instance','seed','domain_path','domain_sha256',
            'problem_path','problem_sha256','initial_utility','maximum_utility','source_selection_role','reference')}
        cost = row['reference']['cost']
        grouped = {}
        for level in MULTIPLIERS if cost else CONTROL_BUDGETS:
            budget = int(Fraction(level)*cost) if cost else level
            grouped.setdefault(budget,[]).append(str(level)+'x' if cost else 'absolute-'+str(level))
        entry['budgets'] = [dict(level=' / '.join(levels),levels=levels,budget=b) for b,levels in grouped.items()]
        rows.append(entry)
    if len(rows) != 28 or len({r['domain'] for r in rows}) != 14:
        raise ValueError('Primary selection changed')
    return dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,
        construction_path=str(source.relative_to(ROOT)),construction_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        multipliers=list(MULTIPLIERS),rounding='floor; retain zero; deduplicate exact budgets',
        control_budgets=list(CONTROL_BUDGETS),instances=rows)


def main():
    target = Path(__file__).with_name('instances.json')
    if target.exists():
        raise ValueError('Refusing to overwrite frozen heuristic selection')
    data = selection();target.write_text(json.dumps(data,indent=2)+'\n')
    print('Frozen',len(data['instances']),'tasks,',sum(len(r['budgets']) for r in data['instances']),'queries, three heuristics.')


if __name__ == '__main__':main()
