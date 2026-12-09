"""Four-method consistency checks and per-query exports for the main campaign."""
from analysis.osfond_heuristic_pilot import summarize as _summarize, export as _export
from campaigns.osfond_main.campaign import CAMPAIGN, VERSION, HEURISTICS, ABLATION_HEURISTICS, PREFLIGHT_HEURISTICS


def summarize(records, *, heuristics=HEURISTICS):
    return _summarize(records, heuristics=heuristics)


def export(run, output):
    import json
    manifest = json.loads((run/'manifest.json').read_text())
    preflight = manifest['profile'] in ('preflight', 'preflight-smoke')
    heuristics = ('utility-sum',) if manifest['profile'] in ('utility-sum','utility-sum-smoke') else ('andor',) if manifest['profile'] in ('adaptive','adaptive-smoke') else PREFLIGHT_HEURISTICS if preflight else ABLATION_HEURISTICS if manifest['profile'] in ('ablation', 'ablation-smoke') else HEURISTICS
    report=json.loads((run/'report.json').read_text())
    version=report['version']
    if version not in ('1','2') or manifest.get('version',version)!=version:
        raise ValueError('Unsupported or mismatched main definition')
    _export(run, output, expected_campaign=(CAMPAIGN, version), heuristics=heuristics)
    if preflight:
        from experiment_support.execution import atomic_json
        report = json.loads((run/'report.json').read_text())
        records = report['records']
        unchecked = [dict(domain=r['domain'], instance=r['instance'], budget=r['budget'],
                          heuristic=r['heuristic'], status=r['status'])
                     for r in records if not r['stop_policy_replayed']]
        atomic_json(output/'validation.json', dict(preflight_version=manifest['preflight_version'],
            jobs=len(records), initial_replays=sum(r['stop_policy_replayed'] for r in records),
            all_inputs_replayed=not unchecked, jobs_without_initial_replay=unchecked,
            note='Resource-limited searches are not errors or completeness proofs. Missing initial replay means preprocessing was not fully checked.'))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    export(args.run, args.output)
