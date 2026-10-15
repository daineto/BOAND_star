"""Uniform single-instance interface to the exploratory FrozenLake families."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile

from . import frozenlake, frozenlake_corner_ports, frozenlake_open_followup
from . import frozenlake_recovery, frozenlake_rooms, frozenlake_stages

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ('corner', 'recovery', 'staircase', 'open-rooms', 'mixed-rooms',
            'corner-bypass', 'top-entry', 'open', 'staggered', 'random', 'barrier')


def top_entry(height):
    """Width-five top-entry control, in the historical probe's coordinates."""
    if isinstance(height, bool) or not isinstance(height, int) or height < 3:
        raise ValueError('Height must be an integer >= 3')
    ice = {(4+x, 1+y) for x in range(5) for y in range(height) if (x, y) != (4, 0)}
    ice.update((x, height) for x in range(9, 12))
    ice.update((x, 2) for x in range(1, 4))
    return {'instance': f'top-entry-w5-h{height}', 'family': 'top-entry',
            'width': 13, 'height': height+2, 'start': [11, height], 'goal': [1, 2],
            'room_origins': [[4, 1]], 'room_widths': [5], 'room_heights': [height],
            'entry_row': height-1, 'exit_row': 1,
            'cells': [[x, y, 'ice' if (x, y) in ice else 'wall']
                      for x in range(13) for y in range(height+2)]}


def build(family, **parameters):
    """Reject unused parameters instead of silently ignoring misspelled controls."""
    if family not in FAMILIES:
        raise ValueError(f'Unknown family: {family}')
    required, optional = {
        'corner': (('height',), ('width',)),
        'recovery': (('height',), ('tail',)),
        'staircase': (('stages',), ('size',)),
        'open-rooms': (('width', 'height', 'stages'), ()),
        'mixed-rooms': (('rooms',), ()),
        'corner-bypass': (('height',), ('stages',)),
        'top-entry': (('height',), ()),
        **{name: (('width', 'height'), ('seed',) if name == 'random' else ())
           for name in ('open', 'staggered', 'random', 'barrier')},
    }[family]
    if set(required) - parameters.keys():
        raise ValueError(f'{family} requires: {", ".join(required)}')
    if parameters.keys() - set(required + optional):
        raise ValueError(f'Unsupported parameters for {family}: {sorted(parameters.keys() - set(required + optional))}')
    p = dict(parameters)
    for key, value in p.items():
        if key not in ('tail', 'rooms') and (isinstance(value, bool) or not isinstance(value, int)
                                            or (value < 1 if key != 'seed' else value < 0)):
            raise ValueError(f'{key} must be a positive integer (seed may be zero)')
    if family == 'corner':
        p.setdefault('width', 3)
        if p['width'] < 3 or p['height'] < 3:
            raise ValueError('Corner dimensions must be >= 3')
    if family == 'barrier' and p['height'] < 3:
        raise ValueError('Barrier height must be >= 3 to leave endpoints on ice')
    if family in ('corner', 'open', 'staggered', 'random', 'barrier'):
        if family == 'staggered' and p['width'] < 3:
            raise ValueError('Staggered width must be >= 3')
        record = frozenlake.grid(family, **p)
    elif family == 'recovery':
        p.setdefault('tail', 'cyclic'); record = frozenlake_recovery.grid(**p)
    elif family == 'staircase':
        p.setdefault('size', 6); record = frozenlake_stages.grid(**p)
    elif family == 'open-rooms':
        record = frozenlake_rooms.grid(**p)
    elif family == 'mixed-rooms':
        record = frozenlake_open_followup.grid(p['rooms'])
    elif family == 'corner-bypass':
        p.setdefault('stages', 1); record = frozenlake_corner_ports.grid(**p)
    else:
        record = top_entry(**p)
    # Historical generators sometimes attach old reference fields. The common
    # interface publishes numerical references only after its own verification.
    for key in ('front', 'reference', 'reference_status', 'policy_assignments'):
        record.pop(key, None)
    return record, p


def geometric_actions(record):
    """Typed movement reference, including absorbing pits and boundary walls."""
    cells = {(x, y): kind for x, y, kind in record['cells']}
    actions = {}
    for source, kind in cells.items():
        if kind == 'wall':
            continue
        choices = []
        if kind == 'ice':
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                near = source[0]+dx, source[1]+dy
                far = source[0]+2*dx, source[1]+2*dy
                if cells.get(near) == 'ice':
                    choices.append((near, far) if cells.get(far) in ('ice', 'pit') else (near,))
        actions[source] = choices
    return actions


def generate(output, family, *, verify=False, oracle_seconds=20, max_nodes=1000000, **parameters):
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    if (isinstance(oracle_seconds, bool) or not math.isfinite(oracle_seconds) or oracle_seconds <= 0
            or isinstance(max_nodes, bool) or not isinstance(max_nodes, int) or max_nodes < 1):
        raise ValueError('Oracle time and node limits must be positive')
    record, parameters = build(family, **parameters)
    text = frozenlake.render(record)
    reference = {'status': 'not_evaluated'}
    record['front'] = None
    if verify:
        from analysis.serial_tradeoff_oracle import original_actions
        from analysis.finite_policy_oracle import front
        with tempfile.TemporaryDirectory(prefix='frozenlake-family-') as tmp:
            problem = Path(tmp)/'problem.pddl'
            problem.write_text(text)
            actions = original_actions(frozenlake.DOMAIN, problem)
        geometric = {frozenlake.label(s): sorted(tuple(sorted(frozenlake.label(t) for t in outcomes))
                     for outcomes in choices) for s, choices in geometric_actions(record).items()}
        actual = {s: sorted(tuple(a['outcomes']) for a in choices) for s, choices in actions.items()}
        if geometric != actual:
            raise ValueError('Geometric transitions disagree with original PDDL')
        result = front({s: [tuple(a['outcomes']) for a in choices] for s, choices in actions.items()},
                       frozenlake.label(record['start']), frozenlake.label(record['goal']),
                       seconds=oracle_seconds, max_nodes=max_nodes)
        record['front'] = frozenlake_corner_ports.encode(result['front'])
        reference = {'status': 'independently_verified', 'original_pddl_actions_audited': True,
                     'oracle_seconds': oracle_seconds, 'max_nodes': max_nodes}
    record['pddl_sha256'] = hashlib.sha256(text.encode()).hexdigest()
    sources = sorted(Path(__file__).parent.glob('frozenlake*.py'))
    if verify:
        sources += [ROOT/'analysis'/name for name in ('finite_policy_oracle.py', 'serial_tradeoff_oracle.py',
                    'reachable_policy_oracle.py', 'frozenlake_tradeoffs.py', 'prp_replay.py')]
    metadata = {'schema_version': 2, 'generator_version': 1, 'family': family,
                'parameters': parameters, 'reference': reference,
                'scope': 'Exploratory candidate; not a frozen selection or planner evaluation.',
                'cost_encoding': 'null front means unknown; string infinity means unbounded worst cost',
                'sources': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                'domain_sha256': hashlib.sha256(frozenlake.DOMAIN.read_bytes()).hexdigest(),
                'instances': [record]}
    encoded = json.dumps(metadata, indent=2, allow_nan=False)+'\n'
    output.mkdir(parents=True)
    (output/'domain.pddl').write_bytes(frozenlake.DOMAIN.read_bytes())
    (output/(record['instance']+'.pddl')).write_text(text)
    (output/'generation.json').write_text(encoded)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('family', choices=FAMILIES)
    parser.add_argument('output', type=Path, help='Fresh output directory')
    for name in ('width', 'height', 'stages', 'size', 'seed'):
        parser.add_argument('--'+name, type=int)
    parser.add_argument('--tail', choices=('cyclic', 'pit'))
    parser.add_argument('--rooms', help='Sequence of A (3x4) and B (5x4) rooms, e.g. AB')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--oracle-seconds', type=float, default=20)
    parser.add_argument('--max-nodes', type=int, default=1000000)
    args = vars(parser.parse_args())
    family, output = args.pop('family'), args.pop('output')
    args = {k: v for k, v in args.items() if v is not None}
    try:
        result = generate(output, family, **args)
    except (ValueError, FileExistsError, RuntimeError) as error:
        parser.exit(1, f'{error}\n')
    print(f"Generated {result['instances'][0]['instance']}: {result['reference']['status']}")


if __name__ == '__main__':
    main()
