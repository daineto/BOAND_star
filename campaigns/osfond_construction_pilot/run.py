"""Run the frozen construction calibration, not the paper comparison."""
import argparse
import json
from pathlib import Path
from experiment_support.osfond_calibration import ROOT, manifest, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    path = ROOT/'benchmarks/osfond/construction_pilot_v1/selection.json'
    selection = json.loads(path.read_text())
    if args.dry_run:
        print(json.dumps(manifest(selection,Path('/RUN'),args.smoke),indent=2))
    else:
        run(selection,path,args.smoke)


if __name__ == '__main__':
    main()
