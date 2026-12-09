"""Inspect or launch the repeated constrained baseline and its paired preflight."""
import argparse
import json
from pathlib import Path
from experiment_support.osfond_repeated_main import ROOT,selection,manifest,run


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--preflight',action='store_true');p.add_argument('--smoke',action='store_true')
    p.add_argument('--dry-run',action='store_true');p.add_argument('--validate',action='store_true')
    p.add_argument('--andor-lookahead',choices=('adaptive','fixed'),default='adaptive')
    p.add_argument('--lookahead-depth',type=int,help='Fixed depth (default 2); adaptive cap is 6')
    p.add_argument('--workers',type=int,default=4);p.add_argument('--memory-kb',type=int,default=6000000)
    p.add_argument('--time-limit',type=float);p.add_argument('--cooperative-seconds',type=float)
    a=p.parse_args();data=selection()
    options=dict(andor_lookahead=a.andor_lookahead,lookahead_depth=a.lookahead_depth,preflight=a.preflight,workers=a.workers,memory_kb=a.memory_kb,time_limit=a.time_limit,cooperative_seconds=a.cooperative_seconds)
    if a.validate or a.dry_run:
        m=manifest(data,Path('/RUN'),a.smoke,**options)
        if a.validate:
            from experiment_support.osfond_calibration import sha
            from planner.backends.downward import native_provenance
            from planner.backends.grounding import translator_provenance
            for r in m['instances']:
                for k in ('domain','problem'):
                    if sha(ROOT/r[k+'_path'])!=r[k+'_sha256']:raise ValueError('Frozen input changed')
            native_provenance();translator_provenance()
            print(json.dumps(dict(profile=m['profile'],tasks=len(m['instances']),queries=len({(j['domain'],j['instance'],j['budget']) for j in m['jobs']}),jobs=len(m['jobs']),andor_lookahead=m['andor_lookahead'],workers=m['workers'],memory_kb=m['memory_kb'],timeout_seconds=m['timeout_seconds']),indent=2))
        else:print(json.dumps(m,indent=2))
        return
    directory,report=run(data,ROOT/'campaigns/osfond_main/instances.json',a.smoke,**options)
    from analysis.osfond_repeated_main import export
    kind=('preflight-smoke-analysis' if a.smoke else 'preflight-analysis') if a.preflight else ('smoke-analysis' if a.smoke else 'analysis')
    print(json.dumps(export(directory,ROOT/'outputs/osfond-repeated-main'/kind/directory.name),indent=2))


if __name__=='__main__':main()
