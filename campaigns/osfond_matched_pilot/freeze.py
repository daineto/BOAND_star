"""Freeze primary assignments only, at 1x/4x or explicit absolute controls."""
import hashlib
import json
from pathlib import Path
from .campaign import CAMPAIGN, VERSION

ROOT = Path(__file__).resolve().parents[2]


def freeze():
    target = Path(__file__).with_name('instances.json')
    if target.exists():
        raise ValueError('Refusing to overwrite the frozen matched selection')
    source = ROOT/'benchmarks/osfond/construction_pilot_v1/selection.json'
    selection = json.loads(source.read_text())
    rows = []
    for row in selection['instances']:
        if row['seed'] != 0:
            continue
        entry = {k:row[k] for k in ('domain','instance','seed','domain_path','domain_sha256',
                    'problem_path','problem_sha256','initial_utility','maximum_utility',
                    'source_selection_role','reference')}
        cost = row['reference']['cost']
        entry['budgets'] = ([dict(level='1x',budget=cost),dict(level='4x',budget=4*cost)]
                            if cost else [dict(level='absolute-low',budget=1),dict(level='absolute-high',budget=16)])
        rows.append(entry)
    if len(rows) != 28 or len({r['domain'] for r in rows}) != 14:
        raise ValueError('Unexpected primary source selection')
    target.write_text(json.dumps(dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,
        construction_path=str(source.relative_to(ROOT)),
        construction_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),instances=rows),indent=2)+'\n')
    print('Frozen 28 primary tasks, two budgets, two algorithms: 112 jobs.')


if __name__ == '__main__':
    freeze()
