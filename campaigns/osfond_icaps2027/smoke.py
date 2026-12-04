"""Validate 24 analytical joint/scalar queries, with no full paper campaign."""
import argparse
import json
from pathlib import Path

from experiment_support.osfond_campaign import manifest, run_smoke
from .campaign import CAMPAIGN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(manifest(CAMPAIGN, Path('/RUN')), indent=2))
        return
    expected = json.loads(Path(__file__).with_name('expected.json').read_text())
    directory, report = run_smoke(CAMPAIGN, expected)
    print(f'Passed: {report["completed_queries"]} queries, {report["validated_policies"]} policies, '
          f'{report["wall_seconds"]:.2f}s. Report: {directory / "smoke-validation.json"}')


if __name__ == '__main__':
    main()
