"""Inspect or execute the fixed main OS/FOND heuristic comparison."""
import argparse
import json
from pathlib import Path
from experiment_support.osfond_main import ROOT, manifest, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--validate', action='store_true', help='Verify inputs and native installation without running searches')
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--utility-sum', action='store_true', help='Supplement only: hmax sum extension without lookahead on all 621 existing queries')
    profile.add_argument('--adaptive', action='store_true', help='Supplement only: adaptive AND/OR on the 621 existing queries; no main controls rerun')
    profile.add_argument('--ablation', action='store_true', help='Only utility-sum on the fixed 26-task subset')
    profile.add_argument('--preflight', action='store_true', help='Short validation: 26 tasks, 1x/2x budgets, all four heuristics (208 jobs)')
    parser.add_argument('--andor-lookahead',choices=('adaptive','fixed'),default=None,
                        help='Fixed depth 2 by default; --adaptive selects max-depth 6 / quota 256')
    parser.add_argument('--lookahead-depth',type=int,help='Fixed depth (default 2); adaptive cap is 6')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--memory-kb', type=int, default=6_000_000, help='Virtual memory per job, in KB')
    parser.add_argument('--time-limit', type=float, help='Whole-job seconds including preprocessing and replay; default 600 (smoke 30, preflight 10)')
    parser.add_argument('--cooperative-seconds', type=float, help='Cooperative whole-job allowance, strictly below --time-limit')
    args = parser.parse_args()
    path = Path(__file__).with_name('instances.json')
    selection = json.loads(path.read_text())
    options = dict(andor_lookahead=args.andor_lookahead,lookahead_depth=args.lookahead_depth,utility_sum=args.utility_sum,adaptive=args.adaptive,ablation=args.ablation, preflight=args.preflight, workers=args.workers, memory_kb=args.memory_kb,
                   time_limit=args.time_limit, cooperative_seconds=args.cooperative_seconds)
    if args.validate:
        from experiment_support.osfond_calibration import sha
        from planner.backends.downward import native_provenance
        from planner.backends.grounding import translator_provenance
        data = manifest(selection, Path('/RUN'), args.smoke, **options)
        for row in data['instances']:
            for key in ('domain', 'problem'):
                if sha(ROOT/row[key+'_path']) != row[key+'_sha256']:
                    raise ValueError('Frozen input changed')
        native_provenance(); translator_provenance()
        print(json.dumps(dict(profile=data['profile'], tasks=len(data['instances']),
                              jobs=len(data['jobs']),andor_lookahead=data['andor_lookahead'], workers=data['workers'],
                              memory_kb=data['memory_kb'], timeout_seconds=data['timeout_seconds']), indent=2))
        return
    if args.dry_run:
        print(json.dumps(manifest(selection, Path('/RUN'), args.smoke, **options), indent=2))
        return
    directory, report = run(selection, path, args.smoke, **options)
    from analysis.osfond_main import export
    kind = ('utility-sum-smoke-analysis' if args.smoke else 'utility-sum-analysis') if args.utility_sum else ('adaptive-smoke-analysis' if args.smoke else 'adaptive-analysis') if args.adaptive else ('preflight-smoke-analysis' if args.smoke else 'preflight-analysis') if args.preflight else ('smoke-analysis' if args.smoke else 'analysis')
    output = ROOT/'outputs/osfond-main'/kind/directory.name
    export(directory, output)


if __name__ == '__main__':
    main()
