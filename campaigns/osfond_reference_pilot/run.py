"""Run the authorized reference-cost stage; no OS construction/calibration jobs."""
import argparse
import json
from pathlib import Path

from experiment_support.reference_pilot import ROOT,manifest,run


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true');p.add_argument('--smoke',action='store_true')
    args=p.parse_args()
    selection=json.loads((ROOT/'benchmarks/osfond/reference_pilot_v1/selection.json').read_text())
    if args.dry_run:print(json.dumps(manifest(selection,Path('/RUN'),args.smoke),indent=2))
    else:run(selection,args.smoke)


if __name__=='__main__':main()
