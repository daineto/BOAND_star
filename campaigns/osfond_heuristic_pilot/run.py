"""Run the authorized fixed heuristic pilot, not the full source collection."""
import argparse,json
from pathlib import Path
from experiment_support.osfond_heuristic_pilot import manifest,run

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--smoke',action='store_true');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    path=Path(__file__).with_name('instances.json');data=json.loads(path.read_text())
    if args.dry_run:print(json.dumps(manifest(data,Path('/RUN'),args.smoke),indent=2))
    else:
        directory,report=run(data,path,args.smoke)
        from analysis.osfond_heuristic_pilot import export
        from experiment_support.osfond_calibration import ROOT
        output=ROOT/'outputs'/'osfond-heuristic-pilot'/('smoke-analysis' if args.smoke else 'analysis')/directory.name
        export(directory,output)

if __name__=='__main__':main()
