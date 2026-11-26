"""Definition 4: bounded longer-budget calibration, not the proposed full pool."""
import argparse
import os
from pathlib import Path
from .run import prepare, execute

CASES = (
    *[('responders',dict(distance=d,victims=n)) for d,n in ((1,3),(2,3),(1,4),(3,2),(5,2),(6,2))],
    *[('tires',dict(detour=d,fallback=f)) for d,f in ((5,4),(5,5),(6,4))],
    *[('truck',dict(risky=r,safe=s)) for r,s in ((5,7),(6,8),(8,10),(8,16))],
    *[('elevators',dict(width=w,shaft=4,floors=h)) for w in (10,11) for h in (2,3)],
)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--dry-run',action='store_true')
    args=p.parse_args()
    if os.environ.get('PYTHONHASHSEED')!='0':raise ValueError('Set PYTHONHASHSEED=0')
    if os.environ.get('BOAND_PROGRESS')=='1':raise ValueError('Disable diagnostic sampling for calibration')
    directory=args.directory.resolve()
    manifest=prepare(directory,profile='followup',cases=CASES,timeout_seconds=60,definition=4,confirmations=())
    print(directory,flush=True)
    if not args.dry_run:execute(directory,manifest)


if __name__=='__main__':main()
