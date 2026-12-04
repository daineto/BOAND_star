"""Validate analytical joint/scalar queries, with no full paper campaign."""
import argparse
import json
from pathlib import Path

from experiment_support.osfond_campaign import manifest, run_smoke
from .campaign import CAMPAIGN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--heuristic-variants', action='store_true',
                           help='Definition 2: add utility-sum and depth-two AND/OR (48 jobs)')
    selection.add_argument('--repeated-baseline', action='store_true',
                           help='Definition 3: matched joint/repeated front enumeration (32 jobs)')
    args = parser.parse_args()
    campaign = CAMPAIGN
    if args.heuristic_variants:
        from .heuristic_campaign import CAMPAIGN as campaign
    elif args.repeated_baseline:
        from .baseline_campaign import CAMPAIGN as campaign
    if args.dry_run:
        print(json.dumps(manifest(campaign, Path('/RUN')), indent=2))
        return
    expected = json.loads(Path(__file__).with_name('expected.json').read_text())
    # Opt-in definitions preserve metric expectations on the same frozen inputs.
    expected['campaign_version'] = campaign.version
    directory, report = run_smoke(campaign, expected)
    print(f'Passed: {report["completed_queries"]} queries, {report["validated_policies"]} policies, '
          f'{report["wall_seconds"]:.2f}s. Report: {directory / "smoke-validation.json"}')


if __name__ == '__main__':
    main()
