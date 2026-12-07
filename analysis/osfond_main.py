"""Four-method consistency checks and per-query exports for the main campaign."""
from analysis.osfond_heuristic_pilot import summarize as _summarize, export as _export
from campaigns.osfond_main.campaign import CAMPAIGN, VERSION, HEURISTICS, ABLATION_HEURISTICS


def summarize(records, *, heuristics=HEURISTICS):
    return _summarize(records, heuristics=heuristics)


def export(run, output):
    import json
    manifest = json.loads((run/'manifest.json').read_text())
    heuristics = ABLATION_HEURISTICS if manifest['profile'] in ('ablation', 'ablation-smoke') else HEURISTICS
    return _export(run, output, expected_campaign=(CAMPAIGN, VERSION), heuristics=heuristics)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    export(args.run, args.output)
