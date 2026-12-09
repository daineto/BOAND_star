"""Join the baseline with existing main AND/OR controls under matched conditions."""
import argparse
import json
from pathlib import Path
from analysis.osfond_repeated_main import export
from experiment_support.execution import atomic_json
from experiment_support.osfond_calibration import sha


def compare(main,baseline,output):
    manifests=[];reports=[]
    for directory,campaign in ((main,'osfond_main'),(baseline,'osfond_repeated_main')):
        m=json.loads((directory/'manifest.json').read_text());r=json.loads((directory/'report.json').read_text())
        if ((m['campaign'],m['profile'])!=(campaign,'paper') or m['version'] not in ('1','2') or
            (r['campaign'],r['version'])!=(campaign,m['version']) or
            json.loads((directory/'status.json').read_text())['state']!='finished'):
            raise ValueError('Require finished full main and baseline profiles')
        key=lambda x:(x['domain'],x['instance'],x['budget'],x['algorithm'],x.get('heuristic','andor'))
        if sorted(key(x) for x in m['jobs'])!=sorted(key(x) for x in r['records']):raise ValueError('Incomplete job inventory')
        manifests.append(m);reports.append(r)
    a,b=manifests
    if a['version']!=b['version']:
        raise ValueError('Main and repeated definitions differ')
    if a['version']=='1':
        if a['heuristics']['andor']!={'version':'andor-utility-loss-v1','lookahead_depth':2} or b['heuristic']!='andor-utility-loss-v1' or b['lookahead_depth']!=2:
            raise ValueError('Main and repeated depth/heuristic differ')
    else:
        from experiment_support.osfond_campaign_lookahead import configuration,metadata
        setting=a['andor_lookahead']
        expected=metadata('andor',configuration(setting['mode'],setting.get('depth',setting.get('max_depth'))))
        if setting!=expected['lookahead_configuration'] or a['heuristics']['andor']!=expected or b.get('andor_lookahead')!=setting or b['heuristic']!=expected['version'] or b['lookahead_depth']!=expected['lookahead_depth']:
            raise ValueError('Main and repeated AND/OR configurations differ')
    for k in ('workers','memory_kb','timeout_seconds','cooperative_whole_job_seconds','selection_version',
              'evaluation_selection_sha256','budget_semantics','utility_seed','pythonhashseed','machine','native','translator','packages'):
        if a[k]!=b[k]:raise ValueError(f'Unmatched comparison condition: {k}')
    checked={p for p in set(a['source_sha256'])|set(b['source_sha256']) if p.startswith('planner/') or p in (
        'experiment_support/osfond_matched.py','experiment_support/execution.py','experiment_support/external_job.py',
        'analysis/osfond_matched.py','analysis/osfond_replay.py')}
    if any(a['source_sha256'].get(p)!=b['source_sha256'].get(p) for p in checked):raise ValueError('Core planner/execution/replay sources differ')
    if any(a['input_sha256'].get(p)!=h for p,h in b['input_sha256'].items()):raise ValueError('Frozen inputs differ')
    controls=[r for r in reports[0]['records'] if r['heuristic']=='andor']
    if {r['algorithm'] for r in controls}!={'joint'} or {r['algorithm'] for r in reports[1]['records']}!={'repeated'}:
        raise ValueError('Unexpected algorithms')
    if output.exists():raise ValueError('Choose a fresh output directory')
    evidence=output/'evidence';evidence.mkdir(parents=True)
    records=controls+reports[1]['records']
    atomic_json(evidence/'manifest.json',dict(campaign='osfond_repeated_main',version=a['version'],profile='derived-comparison',jobs=records))
    atomic_json(evidence/'report.json',dict(campaign='osfond_repeated_main',version=a['version'],records=records,
        artifact_type='joined-existing-observations',provenance=[dict(run=str(d.resolve()),report_sha256=sha(d/'report.json'),manifest_sha256=sha(d/'manifest.json')) for d in (main,baseline)]))
    atomic_json(evidence/'status.json',dict(state='finished'))
    summary=export(evidence,output/'tables')
    print(json.dumps(summary,indent=2));return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('main',type=Path);p.add_argument('baseline',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();compare(a.main,a.baseline,a.output)
