"""Open three-column corner rooms with an outside bypass and isolated ports.

Exploratory family: width-3 core, one-column separator and outside safe route.
No frozen benchmark or campaign is modified. References require verification.
"""
import argparse
import hashlib
import json
from pathlib import Path
from .frozenlake import DOMAIN,render,label

ROOT=Path(__file__).resolve().parents[2]


def parameters(height,stages):
    if isinstance(height,bool) or not isinstance(height,int) or height<4:raise ValueError('Height must be an integer >= 4')
    if isinstance(stages,bool) or not isinstance(stages,int) or stages<1:raise ValueError('Stages must be a positive integer')


def encode(value):
    if isinstance(value,float) and value==float('inf'):return 'infinity'
    if isinstance(value,dict):return {str(k):encode(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [encode(v) for v in value]
    return value


def grid(height,stages=1):
    parameters(height,stages)
    ice=set();entries=[];exits=[];origins=[]
    def line(a,b):
        dx=(b[0]>a[0])-(b[0]<a[0]);dy=(b[1]>a[1])-(b[1]<a[1]);assert not(dx and dy)
        ice.add(a)
        while a!=b:a=(a[0]+dx,a[1]+dy);ice.add(a)
    for i in range(stages):
        x=-14*i;origins.append((x,0))
        ice.update((x+a,b) for a in range(5) for b in range(height)
                   if (a,b)!=(0,0) and not (a==3 and 1<=b<height-1))
        entries.append((x+7,height-2));exits.append((x+1,height+2))
        line((x+4,height-2),entries[-1]);line((x+1,height-1),exits[-1])
        if i:
            previous=exits[i-1];bend=(entries[-1][0],previous[1]);line(previous,bend);line(bend,entries[-1])
    minx=min(x for x,y in ice)-1;miny=min(y for x,y in ice)-1
    shifted={(x-minx,y-miny) for x,y in ice};w=max(x for x,y in shifted)+2;h=max(y for x,y in shifted)+2
    translate=lambda points:[[x-minx,y-miny] for x,y in points]
    return {'instance':f'corner-ports-h{height}-k{stages:02d}','family':'corner-ports-height-tradeoffs',
            'height':h,'width':w,'room_height':height,'room_width':5,'open_core_width':3,'stages':stages,'ports':3,
            'room_origins':translate(origins),'stage_entries':translate(entries),'stage_exits':translate(exits),
            'start':translate(entries[:1])[0],'goal':translate(exits[-1:])[0],
            'cells':[[x,y,'ice' if (x,y) in shifted else 'wall'] for x in range(w) for y in range(h)]}


def predicted_front(height,stages):
    """Formula from the local bounds and composition argument in the report."""
    parameters(height,stages)
    best=13*stages-6;worst=(2*height+20)*stages-12
    return [[best+j*(2*((height+1)//2)-3),worst-2*j] for j in range(stages+1)]


def generate(output,height,stages,verify=False,seconds=20,max_nodes=1000000):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    record=grid(height,stages);text=render(record);record['front']=None;record['reference_status']='not_evaluated'
    record['expected_front']=predicted_front(height,stages)
    record['formula_reference']='docs/studies/frozenlake/frozenlake-corner-ports.md'
    if verify:
        import tempfile
        from analysis.serial_tradeoff_oracle import original_actions
        from analysis.finite_policy_oracle import front
        from .frozenlake_stages import grid_actions
        with tempfile.TemporaryDirectory(prefix='corner-ports-') as tmp:
            p=Path(tmp)/'problem.pddl';p.write_text(text);actions=original_actions(DOMAIN,p)
        assert {label(s):sorted(tuple(sorted(label(t) for t in outs)) for outs in opts) for s,opts in grid_actions(record).items()}=={s:sorted(tuple(a['outcomes']) for a in opts) for s,opts in actions.items()}
        result=front({s:[tuple(a['outcomes']) for a in opts] for s,opts in actions.items()},label(record['start']),label(record['goal']),seconds=seconds,max_nodes=max_nodes)
        record['front']=[[b,'infinity' if z==float('inf') else z] for b,z in result['front']]
        if record['front']!=record['expected_front']:raise ValueError('Independent oracle contradicts formula')
        record['reference_status']='independently_verified';record['oracle']=encode(result)
    sources=[Path(__file__),Path(__file__).with_name('frozenlake.py')]
    if verify:sources += [ROOT/p for p in ('analysis/finite_policy_oracle.py','analysis/serial_tradeoff_oracle.py',
         'analysis/frozenlake_tradeoffs.py','analysis/reachable_policy_oracle.py','analysis/prp_replay.py',
         'experiment_support/benchmark_generators/frozenlake_stages.py')]
    metadata={'generator_version':1,'scope':'Exploratory; analytic formula and independent numerical reference are distinguished',
              'verification_limits':{'seconds':seconds,'max_nodes':max_nodes} if verify else None,
              'domain_sha256':hashlib.sha256(DOMAIN.read_bytes()).hexdigest(),'problem_sha256':hashlib.sha256(text.encode()).hexdigest(),
              'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},'instance':record}
    encoded=json.dumps(metadata,indent=2,allow_nan=False)+'\n'
    output.mkdir(parents=True)
    (output/'domain.pddl').write_bytes(DOMAIN.read_bytes());(output/(record['instance']+'.pddl')).write_text(text)
    (output/'generation.json').write_text(encoded);return metadata


def main():
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);parser.add_argument('--height',type=int,required=True)
    parser.add_argument('--stages',type=int,default=1);parser.add_argument('--verify',action='store_true')
    parser.add_argument('--oracle-seconds',type=float,default=20);parser.add_argument('--max-nodes',type=int,default=1000000)
    args=parser.parse_args()
    result=generate(args.output,args.height,args.stages,args.verify,args.oracle_seconds,args.max_nodes)
    print(json.dumps({key:result['instance'][key] for key in ('instance','front','expected_front','reference_status')}))

if __name__=='__main__':main()
