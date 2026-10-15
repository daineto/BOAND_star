"""Four-room calibration and a heterogeneous open-room negative control."""
import argparse
import hashlib
import json
from pathlib import Path

from .frozenlake import DOMAIN, render
from .frozenlake_stages import grid_actions
from analysis.reachable_policy_oracle import exact_front

ROOT = Path(__file__).resolve().parents[2]
ROOM_WIDTHS = {'A': 3, 'B': 5}
CASES = ('A', 'AAAA', 'B', 'AB')


def grid(types):
    if not types or any(t not in ROOM_WIDTHS for t in types):
        raise ValueError('A nonempty sequence of room types A/B is required')
    ice, origins, entries, exits, widths = set(), [], [], [], []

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
    for i, kind in enumerate(types):
        width = ROOM_WIDTHS[kind]
        if i:
            x -= width + 11
        origins.append((x, 0));widths.append(width)
        ice.update((x + a, b) for a in range(width) for b in range(4) if (a, b) != (width - 1, 0))
        entry, exit = (x + width + 2, 2), (x - 3, 1)
        entries.append(entry);exits.append(exit)
        line(entry, (x + width - 1, 2));line((x, 1), exit)
        if i:
            previous = exits[i - 1]
            path = [previous, (previous[0], -1), (entry[0], -1), entry]
            for source, target in zip(path, path[1:]):
                line(source, target)
    min_x, min_y = min(x for x,y in ice)-1, min(y for x,y in ice)-1
    shifted = {(x-min_x,y-min_y) for x,y in ice}
    width, height = max(x for x,y in shifted)+2, max(y for x,y in shifted)+2
    translate = lambda points: [[x-min_x,y-min_y] for x,y in points]
    return {'instance': 'open-followup-' + ''.join(types), 'room_types': list(types),
            'family': 'open-room-composition-followup', 'stages': len(types), 'ports': 3,
            'width': width, 'height': height, 'start': translate(entries[:1])[0],
            'goal': translate(exits[-1:])[0], 'room_origins': translate(origins),
            'room_widths': widths, 'room_heights': [4]*len(types),
            'stage_entries': translate(entries), 'stage_exits': translate(exits),
            'cells': [[x,y,'ice' if (x,y) in shifted else 'wall'] for x in range(width) for y in range(height)]}


def generate(output):
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    output.mkdir(parents=True)
    (output/'domain.pddl').write_bytes(DOMAIN.read_bytes())
    records=[]
    for types in CASES:
        record=grid(types)
        result=exact_front(grid_actions(record),tuple(record['start']),tuple(record['goal']),
                           max_nodes=1500000,seconds=60)
        record['front']=result['front']
        record['oracle']={k:v for k,v in result.items() if k not in ('front','seconds')}
        record['reference']='complete independent reachable-policy enumeration and proper cyclic bound'
        text=render(record);record['pddl_sha256']=hashlib.sha256(text.encode()).hexdigest()
        (output/(record['instance']+'.pddl')).write_text(text)
        records.append(record)
    sources=[Path(__file__),Path(__file__).with_name('frozenlake.py'),
             Path(__file__).with_name('frozenlake_stages.py'),ROOT/'analysis/reachable_policy_oracle.py']
    metadata={'schema_version':1,'generator_version':1,
              'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              'domain_sha256':hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),
              'scope':'Four fixed follow-up probes after adaptive heterogeneous screening; not a final suite.',
              'instances':records}
    (output/'generation.json').write_text(json.dumps(metadata,indent=2,allow_nan=False)+'\n')
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    print(f'Generated {len(generate(args.output)["instances"])} bounded follow-up probes')


if __name__=='__main__':
    main()
