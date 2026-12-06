"""Build the requested complete benchmark collection; no OS planner campaign."""
import argparse,json
from pathlib import Path
from experiment_support.osfond_suite import ROOT,manifest,run,validate_suite
from .campaign import SOURCE_DATASET,TARGET_DATASET


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dry-run',action='store_true');parser.add_argument('--smoke',action='store_true');parser.add_argument('--validate',action='store_true')
    parser.add_argument('--workers',type=int,choices=range(1,5),default=4)
    parser.add_argument('--recover-from',type=Path)
    args=parser.parse_args()
    if args.validate:print(json.dumps(validate_suite(ROOT/TARGET_DATASET),indent=2));return
    selection=json.loads((ROOT/SOURCE_DATASET/'selection.json').read_text())
    if args.dry_run:print(json.dumps(manifest(selection,Path('/RUN'),args.smoke,workers=args.workers,recover_from=args.recover_from),indent=2))
    else:run(selection,args.smoke,workers=args.workers,recover_from=args.recover_from)

if __name__=='__main__':main()
