"""One original-hard-goal reference attempt, with replayed incumbent checkpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from analysis.reference_replay import replay
from experiment_support.execution import atomic_json
from .backends.grounding import ground_compiled_pddl
from .backends.downward import FactStateTask
from .reference_search import classical, minimax


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('domain',type=Path);parser.add_argument('problem',type=Path)
    parser.add_argument('--mode',choices=('deterministic','robust'),required=True)
    parser.add_argument('--heuristic',choices=('hmax','lmcut'),default='hmax')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cooperative-seconds',type=float,default=58)
    args=parser.parse_args(argv)
    if args.output.exists():parser.error('Output exists')
    if args.mode!='deterministic' and args.heuristic!='hmax':
        parser.error('LM-cut is validated here only for classical reference searches')
    started=time.monotonic()
    def save(result):
        value=dict(result,grounding_seconds=grounding_seconds,heuristic_setup_seconds=setup_seconds,
                   elapsed_seconds=time.monotonic()-started,
                   domain_sha256=hashlib.sha256(args.domain.read_bytes()).hexdigest(),
                   problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),
                   heuristic='native-unit-'+args.heuristic,grounder='pinned-downward-direct',
                   translation=grounded.translation_provenance)
        value['replayed']=replay(grounded,result) is not None
        atomic_json(args.output,value)
    try:
        grounded=ground_compiled_pddl(args.domain,args.problem,direct=True)
        grounding_seconds=time.monotonic()-started
        tick=time.monotonic();task=FactStateTask(grounded,args.heuristic);setup_seconds=time.monotonic()-tick
        solve=classical if args.mode=='deterministic' else minimax
        result=solve(task,expired=lambda:time.monotonic()-started>=args.cooperative_seconds,checkpoint=save)
        save(result)
        print(json.dumps({k:v for k,v in result.items() if k!='reference'}),flush=True)
    except MemoryError:
        if not args.output.exists():atomic_json(args.output,dict(mode=args.mode,complete=False,optimal=False,reference=None,error='memory-error'))
    except (ValueError,RuntimeError) as error:
        atomic_json(args.output,dict(mode=args.mode,complete=False,optimal=False,reference=None,
                                    error=f'{type(error).__name__}: {error}'))
    return 0


if __name__=='__main__':raise SystemExit(main())
