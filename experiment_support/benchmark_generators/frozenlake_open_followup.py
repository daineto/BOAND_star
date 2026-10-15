"""Four-room calibration and a heterogeneous open-room negative control."""
import argparse
import hashlib
import json
from pathlib import Path

from .frozenlake import DOMAIN, render
from .frozenlake_rooms import compose_rooms
from .frozenlake_stages import grid_actions
from analysis.reachable_policy_oracle import exact_front

ROOT = Path(__file__).resolve().parents[2]
ROOM_WIDTHS = {'A': 3, 'B': 5}
CASES = ('A', 'AAAA', 'B', 'AB')


def grid(types):
    if not types or any(t not in ROOM_WIDTHS for t in types):
        raise ValueError('A nonempty sequence of room types A/B is required')
    return {'instance': 'open-followup-' + ''.join(types), 'room_types': list(types),
            'family': 'open-room-composition-followup',
            **compose_rooms([(ROOM_WIDTHS[kind], 4) for kind in types])}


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
    sources=[Path(__file__),Path(__file__).with_name('frozenlake.py'),Path(__file__).with_name('frozenlake_rooms.py'),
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
