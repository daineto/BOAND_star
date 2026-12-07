"""Resolve the approved evaluation subset without changing frozen construction."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SELECTION = Path(__file__).with_name('evaluation-selection-v2.json')


def load_selection(selection_path=SELECTION):
    definition = json.loads(Path(selection_path).read_text())
    source = ROOT / definition['source_manifest']
    if hashlib.sha256(source.read_bytes()).hexdigest() != definition['source_manifest_sha256']:
        raise ValueError('Frozen source manifest changed')
    rows = json.loads(source.read_text())['instances']
    excluded = set(definition['excluded_domains'])
    limits = definition.get('instance_number_limits', {})

    def included(row):
        domain = row['domain']
        return domain not in excluded and (domain not in limits or
               int(row['instance'].removeprefix('p')) <= limits[domain])

    selected = [r for r in rows if included(r)]
    omitted = [r for r in rows if not included(r)]
    identity = lambda r: f"{r['domain']}/{r['instance']}"
    if ([identity(r) for r in selected] != definition['instances'] or
            [identity(r) for r in omitted] != definition['excluded_instances']):
        raise ValueError('Evaluation selection differs from frozen identities')
    summary = dict(
        tasks=len(selected), domains=len({r['domain'] for r in selected}),
        normalized_queries=sum(len(r['budgets']) for r in selected
                               if r['reference']['kind'] == 'optimal-classical'),
        control_queries=sum(len(r['budgets']) for r in selected
                            if r['reference']['kind'] != 'optimal-classical'))
    if summary != definition['expected']:
        raise ValueError('Evaluation counts differ from approved selection')
    return dict(definition, summary=summary, instances=selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate', action='store_true',
                        help='Also validate the complete frozen source inventory')
    parser.add_argument('--manifest', action='store_true',
                        help='Print selected task records, paths and budgets')
    args = parser.parse_args()
    selected = load_selection()
    if args.validate:
        from experiment_support.osfond_suite import validate_suite
        validate_suite(ROOT / Path(selected['source_manifest']).parent)
    print(json.dumps(selected if args.manifest else dict(
        selection_version=selected['selection_version'],
        excluded_domains=selected['excluded_domains'], **selected['summary']), indent=2))


if __name__ == '__main__':
    main()
