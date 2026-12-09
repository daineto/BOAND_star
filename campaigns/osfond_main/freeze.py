"""Freeze approved selection v2 for the main campaign; never rerun references."""
import json
from pathlib import Path
from campaigns.osfond_full_suite.selection import load_selection, SELECTION, ROOT
from experiment_support.osfond_calibration import sha
from .campaign import CAMPAIGN, INPUT_VERSION


def selection():
    source = load_selection()
    keys = ('domain', 'instance', 'seed', 'budgets', 'initial_utility',
            'maximum_utility', 'domain_path', 'domain_sha256',
            'problem_path', 'problem_sha256', 'structural_duplicate_of')
    rows = [dict({k: r[k] for k in keys},
                 reference={k: r['reference'][k] for k in ('kind', 'cost')})
            for r in source['instances']]
    ablation = []
    for domain in sorted({r['domain'] for r in rows}):
        group = sorted((r for r in rows if r['domain'] == domain),
                       key=lambda r: int(r['instance'][1:]))
        ablation.extend(f"{r['domain']}/{r['instance']}" for r in (group[0], group[len(group)//2]))
    return dict(schema_version=1, campaign=CAMPAIGN, version=INPUT_VERSION,
                selection_version=source['selection_version'],
                evaluation_selection_path=str(SELECTION.relative_to(ROOT)),
                evaluation_selection_sha256=sha(SELECTION),
                construction_path=source['source_manifest'],
                construction_sha256=source['source_manifest_sha256'],
                ablation_rule='First and upper-median numeric instance per domain, within main selection',
                ablation_instances=ablation, instances=rows)


def main():
    path = Path(__file__).with_name('instances.json')
    with path.open('x') as stream:
        json.dump(selection(), stream, indent=2)
        stream.write('\n')
    print(path)


if __name__ == '__main__':
    main()
