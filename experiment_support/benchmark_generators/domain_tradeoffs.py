"""Small fixed-domain diagnostic candidates, not a frozen benchmark selection."""


def problem(name,domain,objects,init,goal):
    return f'(define (problem {name}) (:domain {domain})\n(:objects {objects})\n(:init '+ ' '.join(f'({s})' for s in init)+f')\n(:goal {goal}))\n'


def candidates():
    yield 'doors','return-corridor',problem('return-corridor','doors','s a g - location da db df - door',
        ['player-at s','initial-location s','final-location g','open da','open db','closed df',
         'door-in da a','door-out da s','door-in db s','door-out db a','door-in df g','door-out df a'],'(player-at g)'), 'Adds a return corridor; canonical generator is a directed chain'
    edges=[('s','a'),('a','g'),('s','b'),('b','c'),('c','g')]
    yield 'beam-walk','branched-beams',problem('branched-beams','beam-walk','s a b c g - location',
        ['position s',*[f'next-fwd {s} {t}' for s,t in edges],*[f'next-bwd {t} {s}' for s,t in edges],
         *[f'ladder-at {s}' for s in ('s','b','c','g')]],'(and (up) (position g))'), 'Branched beam network; backward edges reverse forward edges'
    edges=[('s','a'),('a','g'),('b','s'),('b','c'),('c','d'),('d','e'),('e','g')]
    yield 'chain-of-rooms','route-choice',problem('route-choice','chainOfRooms','s a b c d e g - room',
        ['agent_position s','visited s','light_off s','light_off a',*[f'door_unlocked {s}' for s in ('b','c','d','e')],
         *[f'adjacent {s} {t}' for s,t in edges]],'(visited g)'), 'General room graph and target-room visitation, not visit-all linear chain'
    yield 'elevators','gate-or-lift',problem('gate-or-lift','elevators',
        'f2 - floor p2 - pos e1 e2 - elevator c - coin',
        ['dec_f f2 f1','dec_p p2 p1','at f1 p1','gate f1 p1','in e1 f1','shaft e1 p1',
         'in e2 f2','shaft e2 p2','coin-at c f1 p2'],'(have c)'), 'Two-floor two-lift alternative around a resetting gate'
    roads=[('s','a'),('a','b'),('b','g'),('a','c'),('c','d'),('d','e'),('e','g'),('s','x'),('x','d')]
    yield 'st_tires','conditional-detour',problem('conditional-detour','tire',
        's a b c d e x g - location',['vehicle-at s','not-flattire','hasspare',
         *[f'road {s} {t}' for s,t in roads],*[f'spare-in {s}' for s in ('c','d','e','x')]],'(vehicle-at g)'), 'Initial carried spare; shortcut chosen only while spare survives'
    roads_short=[('s','a'),('a','b')];roads_safe=[('b','g'),('s','c'),('c','d'),('d','e'),('e','g')]
    yield 'tireworld-truck','stocked-shortcut',problem('stocked-shortcut','tire-truck',
        's a b c d e g - location ta tb - tire',
        ['initial-location s','car-at s','truck-at s','not-flattire',*[f'free {s}' for s in ('s','a','b','c','d','e','g')],
         *[f'car-spiky-road {s} {t}' for s,t in roads_short],*[f'car-road {s} {t}' for s,t in roads_safe],
         'tire-at ta a','tire-at tb b'],'(car-at g)'), 'Locally stocked tires, risky short route versus normal long route; truck is inactive'
    yield 'mod_first_responders','treatment-choice',problem('treatment-choice','first-response',
        's h - location v - victim u - medical_unit',
        ['victim-at v s','victim-status v hurt','medical-unit-at u s','hospital h','adjacent h s','adjacent s h'],
        '(victim-status v healthy)'), 'On-scene treatment versus deterministic hospital treatment'
    yield 'islands','bridge-or-swim',problem('bridge-or-swim','islands','s a g - location',
        ['person-alive','person-at s','bridge-clear','road s a','bridge-road a g','swim-road s g'],
        '(and (person-alive) (person-at g))'), 'Deterministic bridge route and lethal swimming shortcut control'
    yield 'tireworld','repair-retry',problem('repair-retry','tire','s a g - location',
        ['vehicle-at s','not-flattire','spare-in a','road s a','road a g'],'(vehicle-at g)'), 'Mandatory intermediate repair with nondeterministic retry control'


def blocks_problem(name,initial,goal,detonated=()):
    """Stacks are bottom-to-top; preserve support, clear and hand invariants."""
    blocks=sorted(b for stack in initial for b in stack)
    init=['emptyhand','no-destroyed-table',*[f'no-destroyed {b}' for b in blocks],
          *[f'{"detonated" if b in detonated else "no-detonated"} {b}' for b in blocks]]
    for stack in initial:
        init += [f'on-table {stack[0]}',f'clear {stack[-1]}']
        init += [f'on {top} {bottom}' for bottom,top in zip(stack,stack[1:])]
    goals=[]
    for stack in goal:
        goals.append(f'(on-table {stack[0]})')
        goals += [f'(on {top} {bottom})' for bottom,top in zip(stack,stack[1:])]
    return problem(name,'exploding-blocksworld',' '.join(blocks)+' - block',init,'(and '+' '.join(goals)+')')


def all_candidates():
    yield from candidates()
    yield 'blocksworld-ex','blocks-control',blocks_problem('blocks-control',(('a',),('b','c')),(('a','c'),('b',))), 'Three-block arrangement control; no tradeoff found in the bounded sample'


def extra_blocks():
    pairs=[((('a',),('c','d','b')),(('a','c'),('b',),('d',))),
           ((('a','b','c','d'),),(('a',),('c',),('d','b'))),
           ((('a',),('c','b','d')),(('b','c','d','a'),))]
    for i,(initial,goal) in enumerate(pairs):
        name=f'blocks-n4-{i:02d}'
        yield 'blocksworld-ex',name,blocks_problem(name,initial,goal),'Bounded four-block follow-up; no independent full-graph reference within initial limits'


def generate(output):
    import hashlib,json
    from pathlib import Path
    from .frozenlake import ROOT
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    records=[]
    for domain,name,text,scope in (*all_candidates(),*extra_blocks()):
        folder=output/domain
        (folder/'instances').mkdir(parents=True,exist_ok=True)
        source=ROOT/'benchmarks/icaps2025'/domain/'domain.pddl'
        (folder/'domain.pddl').write_bytes(source.read_bytes())
        problem_file=folder/'instances'/(name+'.pddl');problem_file.write_text(text)
        records.append({'domain':domain,'instance':name,'scope':scope,'domain_path':str((folder/'domain.pddl').resolve()),
                        'problem_path':str(problem_file.resolve()),'domain_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                        'problem_sha256':hashlib.sha256(problem_file.read_bytes()).hexdigest(),'extra_blocks':name.startswith('blocks-n4-')})
    metadata={'definition':'bounded-domain-screen-1','selection':'Exploratory witnesses and controls; not a finalized instance suite',
              'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'instances':records}
    (output/'generation.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return metadata


def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    args=p.parse_args();print(f'Generated {len(generate(args.output)["instances"])} exploratory candidates')


if __name__=='__main__':main()
