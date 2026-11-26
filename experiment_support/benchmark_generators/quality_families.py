"""Parameterized candidates under four unchanged ICAPS domain encodings.

Exploratory inputs, not a frozen suite. Parameters change geometry/resources or
subgoals, never action effects, costs or solution semantics. No front is assumed.
"""
import argparse
import hashlib
import json
from pathlib import Path
from .domain_tradeoffs import problem

ROOT = Path(__file__).resolve().parents[2]
DOMAINS = {'responders': 'mod_first_responders', 'tires': 'st_tires',
           'truck': 'tireworld-truck', 'elevators': 'elevators'}
DEFAULTS = {'responders': dict(distance=1, victims=1),
            'tires': dict(detour=4, fallback=4),
            'truck': dict(risky=2, safe=4),
            'elevators': dict(width=8, shaft=4, floors=3, duplicates=1)}
SCOPES = {
    'responders': 'Shared-origin injured victims, one ambulance and a hospital at the end of a bidirectional road. Uses the local modified responder domain, including reanimation.',
    'tires': 'Initially carried spare; conditional unstocked shortcut, stocked detour and independently stocked fallback. Directed acyclic road network.',
    'truck': 'Stocked spiky shortcut versus deterministic detour. Truck has no roads and is inactive; this family isolates route/repair choices, not truck logistics.',
    'elevators': 'Structured variation of ICAPS p06: two shafts, coin collection across floors, resetting gates and optional third-floor bypass. Multiple coins may occupy the same tile.',
}


def parameters(family, supplied):
    values = dict(DEFAULTS[family])
    if supplied.keys() - values.keys():
        raise ValueError('Unsupported family parameters')
    values.update(supplied)
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in values.values()):
        raise ValueError('Parameters must be positive integers')
    if family == 'tires' and not 4 <= values['fallback'] <= values['detour']:
        raise ValueError('Require 4 <= fallback <= detour')
    if family == 'truck' and not values['risky']+2 <= values['safe'] <= 2*values['risky']:
        raise ValueError('Require risky+2 <= safe <= 2*risky')
    if family == 'elevators' and not (values['floors'] in (2, 3) and 3 <= values['shaft'] <= values['width']-3):
        raise ValueError('Require floors in {2,3} and 3 <= shaft <= width-3')
    return values


def render(family, **supplied):
    p = parameters(family, supplied)
    name = family+'-'+ '-'.join(f'{k}{v}' for k,v in p.items())
    if family == 'responders':
        locations = [f'l{i}' for i in range(p['distance']+1)]
        victims = [f'v{i}' for i in range(p['victims'])]
        init = ['medical-unit-at u l0', f'hospital {locations[-1]}']
        init += [f'adjacent {a} {b}' for a,b in zip(locations, locations[1:])]
        init += [f'adjacent {b} {a}' for a,b in zip(locations, locations[1:])]
        init += [f'victim-at {v} l0' for v in victims]+[f'victim-status {v} hurt' for v in victims]
        objects = ' '.join(locations)+' - location '+' '.join(victims)+' - victim u - medical_unit'
        text = problem(name, 'first-response', objects, init, '(and '+' '.join(f'(victim-status {v} healthy)' for v in victims)+')')
    elif family == 'tires':
        detour = [f'c{i}' for i in range(p['detour']-1)]
        prefix = [f'x{i}' for i in range(p['fallback']-3)]
        nodes = ['s','a','b','g', *detour, *prefix]
        edges = [('s','a'),('a','b'),('b','g')]
        edges += list(zip(['a',*detour], [*detour,'g']))
        edges += list(zip(['s',*prefix], [*prefix,detour[-2]]))
        init = ['vehicle-at s', 'not-flattire', 'hasspare']
        init += [f'road {a} {b}' for a,b in edges]+[f'spare-in {n}' for n in (*detour,*prefix)]
        text = problem(name,'tire',' '.join(nodes)+' - location',init,'(vehicle-at g)')
    elif family == 'truck':
        risk = [f'r{i}' for i in range(p['risky'])]
        safe = [f'd{i}' for i in range(p['safe']-1)]
        nodes = ['s','g',*risk,*safe]
        tires = [f't{i}' for i in range(len(risk))]
        init = ['initial-location s','car-at s','truck-at s','not-flattire']
        init += [f'free {n}' for n in nodes]
        init += [f'car-spiky-road {a} {b}' for a,b in zip(['s',*risk[:-1]],risk)]
        init += [f'car-road {a} {b}' for a,b in [(risk[-1],'g'),*zip(['s',*safe],[*safe,'g'])]]
        init += [f'tire-at {t} {n}' for t,n in zip(tires,risk)]
        text = problem(name,'tire-truck',' '.join(nodes)+' - location '+' '.join(tires)+' - tire',init,'(car-at g)')
    else:
        w,a,h = p['width'],p['shaft'],p['floors']
        coin_tiles = [(1,a),(1,w),(2,w-2),(2,w-3),(1,w-2)] + [(1,w)]*p['duplicates']
        coins = [f'c{i}' for i in range(len(coin_tiles))]
        init = ['at f1 p1',f'shaft e1 p{a}',f'shaft e2 p{w}','in e1 f2','in e2 f2']
        init += [f'dec_f f{i} f{i-1}' for i in range(2,h+1)]
        init += [f'dec_p p{i} p{i-1}' for i in range(2,w+1)]
        init += [f'coin-at {c} f{f} p{x}' for c,(f,x) in zip(coins,coin_tiles)]
        init += ['gate f2 p2','gate f2 p3',f'gate f2 p{w}']
        if h == 3: init += ['gate f3 p2',f'gate f3 p{a}']
        objects = ' '.join(f'f{i}' for i in range(2,h+1))+' - floor '+' '.join(f'p{i}' for i in range(2,w+1))+' - pos e1 e2 - elevator '+' '.join(coins)+' - coin'
        text = problem(name,'elevators',objects,init,'(and '+' '.join(f'(have {c})' for c in coins)+')')
    return name, text, p


def generate(family, output, **supplied):
    name, text, p = render(family, **supplied)
    output = Path(output)
    if output.exists(): raise FileExistsError(output)
    source = ROOT/'benchmarks/icaps2025'/DOMAINS[family]/'domain.pddl'
    output.mkdir(parents=True)
    (output/'domain.pddl').write_bytes(source.read_bytes())
    target = output/(name+'.pddl'); target.write_text(text)
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    metadata = dict(schema_version=1, definition='quality-families-1', family=family,
                    domain=DOMAINS[family], instance=name, parameters=p, scope=SCOPES[family],
                    reference_front=None, domain_path=str((output/'domain.pddl').resolve()),
                    problem_path=str(target.resolve()), domain_sha256=sha(source),
                    problem_sha256=sha(target), generator_sha256=sha(Path(__file__)))
    (output/'generation.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='family',required=True)
    for family, defaults in DEFAULTS.items():
        child = sub.add_parser(family)
        child.add_argument('output',type=Path)
        for key,value in defaults.items(): child.add_argument('--'+key,type=int,default=value)
    args = vars(parser.parse_args()); family=args.pop('family'); output=args.pop('output')
    print(generate(family,output,**args)['instance'])


if __name__ == '__main__': main()
