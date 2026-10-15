"""Generate rectangular open FrozenLake rooms joined by narrow corridors.

Room dimensions describe the open interior, not the padded whole-map rectangle.
Generation alone does not establish solution costs or front cardinality.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile

from .frozenlake import DOMAIN, label, render

ROOT = Path(__file__).resolve().parents[2]


def compose_rooms(dimensions):
    """Compose (width, height) interiors using the existing fixed interfaces."""
    dimensions = tuple(dimensions)
    if not dimensions:
        raise ValueError('At least one room is required')
    for width, height in dimensions:
        if (not isinstance(width, int) or isinstance(width, bool) or width < 2
                or not isinstance(height, int) or isinstance(height, bool) or height < 3):
            raise ValueError('Room width must be an integer >= 2 and height an integer >= 3')
    ice, origins, entries, exits = set(), [], [], []

    def line(source, target):
        dx = (target[0] > source[0]) - (target[0] < source[0])
        dy = (target[1] > source[1]) - (target[1] < source[1])
        if dx and dy:
            raise ValueError('Corridors must be axis aligned')
        ice.add(source)
        while source != target:
            source = source[0] + dx, source[1] + dy
            ice.add(source)

    x = 0
    for i, (width, height) in enumerate(dimensions):
        if i:
            x -= width + 11
        origins.append((x, 0))
        ice.update((x + a, b) for a in range(width) for b in range(height)
                   if (a, b) != (width - 1, 0))
        entry, exit = (x + width + 2, 2), (x - 3, 1)
        entries.append(entry)
        exits.append(exit)
        line(entry, (x + width - 1, 2))
        line((x, 1), exit)
        if i:
            previous = exits[i - 1]
            path = [previous, (previous[0], -1), (entry[0], -1), entry]
            for source, target in zip(path, path[1:]):
                line(source, target)
    min_x, min_y = min(x for x, y in ice) - 1, min(y for x, y in ice) - 1
    shifted = {(x - min_x, y - min_y) for x, y in ice}
    width, height = max(x for x, y in shifted) + 2, max(y for x, y in shifted) + 2
    translate = lambda points: [[x - min_x, y - min_y] for x, y in points]
    return {'stages': len(dimensions), 'ports': 3, 'width': width, 'height': height,
            'start': translate(entries[:1])[0], 'goal': translate(exits[-1:])[0],
            'room_origins': translate(origins), 'room_widths': [w for w, h in dimensions],
            'room_heights': [h for w, h in dimensions],
            'stage_entries': translate(entries), 'stage_exits': translate(exits),
            'cells': [[x, y, 'ice' if (x, y) in shifted else 'wall']
                      for x in range(width) for y in range(height)]}


def grid(width, height, stages):
    if not isinstance(stages, int) or isinstance(stages, bool) or stages < 1:
        raise ValueError('Stages must be a positive integer')
    return {'instance': f'open-w{width}-h{height}-k{stages:02d}',
            'family': 'parameterized-open-rooms', **compose_rooms([(width, height)] * stages)}


def generate(output, *, width, height, stages, verify=False, max_nodes=1500000, oracle_seconds=60):
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    if (not isinstance(max_nodes, int) or isinstance(max_nodes, bool) or max_nodes < 1
            or not isinstance(oracle_seconds, (int, float)) or isinstance(oracle_seconds, bool)
            or not math.isfinite(oracle_seconds) or oracle_seconds <= 0):
        raise ValueError('Oracle node/time limits must be positive')
    record = grid(width, height, stages)
    text = render(record)
    record.update(front=None, reference={'status': 'not_evaluated'})
    sources = [Path(__file__), Path(__file__).with_name('frozenlake.py')]
    if verify:
        from analysis.reachable_policy_oracle import exact_front
        from analysis.serial_tradeoff_oracle import original_actions
        from .frozenlake_stages import grid_actions
        # Complete verification before publishing any output. Limits are errors,
        # not partial references, and a failed check leaves no generated folder.
        with tempfile.TemporaryDirectory(prefix='open-room-check-') as temporary:
            problem = Path(temporary) / 'problem.pddl'
            problem.write_text(text)
            choices = original_actions(DOMAIN, problem)
        expected = {label(s): sorted(tuple(sorted(label(t) for t in outcomes)) for outcomes in values)
                    for s, values in grid_actions(record).items()}
        actual = {s: sorted(tuple(a['outcomes']) for a in values) for s, values in choices.items()}
        if actual != expected:
            raise ValueError('Geometric actions disagree with original PDDL')
        result = exact_front({s: [tuple(a['outcomes']) for a in values] for s, values in choices.items()},
                             label(record['start']), label(record['goal']),
                             max_nodes=max_nodes, seconds=oracle_seconds)
        record['front'] = [[best, 'infinity' if worst == float('inf') else worst]
                           for best, worst in result['front']]
        record['reference'] = {'status': 'independently_verified', 'original_pddl_actions_audited': True,
                               'max_nodes': max_nodes, 'oracle_seconds': oracle_seconds,
                               **{k: v for k, v in result.items() if k not in ('front', 'seconds')}}
        sources += [Path(__file__).with_name('frozenlake_stages.py'),
                    ROOT / 'analysis/reachable_policy_oracle.py', ROOT / 'analysis/serial_tradeoff_oracle.py',
                    ROOT / 'analysis/prp_replay.py', ROOT / 'analysis/frozenlake_tradeoffs.py']
    record['pddl_sha256'] = hashlib.sha256(text.encode()).hexdigest()
    metadata = {'schema_version': 1, 'generator_version': 1,
                'parameters': {'room_width': width, 'room_height': height, 'stages': stages,
                               'port_length': 3, 'entrance_row': 2, 'exit_row': 1,
                               'connector_runs': [2, 6, 3]},
                'sources': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                'domain_sha256': hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
                'cost_encoding': 'null front means unknown; string infinity means unbounded worst cost',
                'scope': 'Generated candidate, outside frozen benchmark/campaign selections.',
                'instances': [record]}
    output.mkdir(parents=True)
    (output / 'domain.pddl').write_bytes(DOMAIN.read_bytes())
    (output / (record['instance'] + '.pddl')).write_text(text)
    (output / 'generation.json').write_text(json.dumps(metadata, indent=2, allow_nan=False) + '\n')
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='Fresh output directory')
    parser.add_argument('--width', type=int, required=True, help='Room interior width, at least 2')
    parser.add_argument('--height', type=int, required=True, help='Room interior height, at least 3')
    parser.add_argument('--stages', type=int, required=True, help='Number of identical rooms, at least 1')
    parser.add_argument('--verify', action='store_true', help='Audit original PDDL and independently enumerate the front')
    parser.add_argument('--max-nodes', type=int, default=1500000)
    parser.add_argument('--oracle-seconds', type=float, default=60)
    args = parser.parse_args()
    try:
        result = generate(args.output, width=args.width, height=args.height, stages=args.stages,
                          verify=args.verify, max_nodes=args.max_nodes, oracle_seconds=args.oracle_seconds)
    except (ValueError, FileExistsError, RuntimeError) as error:
        parser.exit(1, f'{error}\n')
    print(f"Generated {result['instances'][0]['instance']}: {result['instances'][0]['reference']['status']}")


if __name__ == '__main__':
    main()
