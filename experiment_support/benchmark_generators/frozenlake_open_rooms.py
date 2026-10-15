"""Connect copies of the open verified-03 map through narrow corridors."""
import argparse
import hashlib
import json
from pathlib import Path

from .frozenlake import DOMAIN, render
from .frozenlake_stages import grid_actions
from analysis.reachable_policy_oracle import exact_front

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'benchmarks/journal_tradeoffs/frozenlake/generation.json'


def source_room():
    return next(r for r in json.loads(SOURCE.read_text())['instances'] if r['instance'] == 'verified-03')


def original():
    room = source_room()
    return {key: room[key] for key in ('width', 'height', 'start', 'goal', 'cells')} | {
        'instance': 'verified03-control', 'family': 'original-open-room-control',
        'stages': 1, 'ports': 0, 'room_origins': [[0, 0]], 'source_instance': 'verified-03'}


def grid(stages, ports=3):
    if not isinstance(stages, int) or isinstance(stages, bool) or stages < 1:
        raise ValueError('Stages must be a positive integer')
    if not isinstance(ports, int) or isinstance(ports, bool) or ports < 2:
        raise ValueError('Port length must be an integer at least two')
    room = source_room()
    if room['width'] != 3 or room['height'] != 4 or any(t not in ('ice', 'wall') for x, y, t in room['cells']):
        raise ValueError('This connector is defined for the preserved verified-03 room')
    ice, origins, entries, exits = set(), [], [], []

    def line(source, target):
        dx = (target[0] > source[0]) - (target[0] < source[0])
        dy = (target[1] > source[1]) - (target[1] < source[1])
        if dx and dy:
            raise ValueError('Only axis-aligned corridors are allowed')
        ice.add(source)
        while source != target:
            source = source[0] + dx, source[1] + dy
            ice.add(source)

    for stage in range(stages):
        x = -(2 * ports + 8) * stage
        origins.append((x, 0))
        ice.update((x + a, b) for a, b, kind in room['cells'] if kind == 'ice')
        entry, exit = (x + 2 + ports, 2), (x - ports, 1)
        entries.append(entry)
        exits.append(exit)
        line(entry, (x + 2, 2))
        line((x, 1), exit)
        if stage:
            previous = exits[stage - 1]
            path = [previous, (previous[0], -1), (entry[0], -1), entry]
            for source, target in zip(path, path[1:]):
                line(source, target)
    min_x, min_y = min(x for x, y in ice) - 1, min(y for x, y in ice) - 1
    shifted = {(x - min_x, y - min_y) for x, y in ice}
    width = max(x for x, y in shifted) + 2
    height = max(y for x, y in shifted) + 2
    translate = lambda points: [[x - min_x, y - min_y] for x, y in points]
    return {'instance': f'open-rooms-k{stages:02d}-p{ports}', 'family': 'connected-open-rooms',
            'stages': stages, 'ports': ports, 'source_instance': 'verified-03',
            'width': width, 'height': height, 'start': translate(entries[:1])[0],
            'goal': translate(exits[-1:])[0], 'room_origins': translate(origins),
            'stage_entries': translate(entries), 'stage_exits': translate(exits),
            'cells': [[x, y, 'ice' if (x, y) in shifted else 'wall']
                      for x in range(width) for y in range(height)],
            'scope': 'Copies preserve all 12 room tile types; only exterior ports/corridors are added.'}


def generate(output):
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    output.mkdir(parents=True)
    (output / 'domain.pddl').write_bytes(DOMAIN.read_bytes())
    records = [original(), grid(1, 2)] + [grid(stages) for stages in (1, 2, 3)]
    for record in records:
        result = exact_front(grid_actions(record), tuple(record['start']), tuple(record['goal']))
        record['front'] = result['front']
        record['oracle'] = {k: v for k, v in result.items() if k not in ('front', 'seconds')}
        text = render(record)
        record['pddl_sha256'] = hashlib.sha256(text.encode()).hexdigest()
        record['reference'] = 'complete independent reachable strong-policy enumeration and proper cyclic bound'
        (output / (record['instance'] + '.pddl')).write_text(text)
    sources = [Path(__file__), Path(__file__).with_name('frozenlake.py'),
               Path(__file__).with_name('frozenlake_stages.py'), ROOT / 'analysis/reachable_policy_oracle.py', SOURCE]
    metadata = {'schema_version': 1, 'generator_version': 1,
                'sources': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                'domain_sha256': hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
                'scope': 'Adaptive open-room composition follow-up; five fixed validation cases, not a final suite.',
                'instances': records}
    (output / 'generation.json').write_text(json.dumps(metadata, indent=2, allow_nan=False) + '\n')
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(f'Generated {len(generate(args.output)["instances"])} fixed open-room checks')


if __name__ == '__main__':
    main()
