"""Join the broad adaptive check to its exact, previously recorded screen."""
import argparse
import hashlib
import json
from pathlib import Path
from analysis.osfond_heuristic_pilot import summarize
from analysis.osfond_depth_decision import summarize as depth_summary

# Exact source pairs reviewed for this study: only new quota/configuration paths
# and campaign plumbing were added. Planner/executor/replay sources must match.
ADAPTER_PAIRS = {'experiment_support/osfond_adaptive_worker.py': ('3a7d02211cc6558078f2ce631b14e1e038c1e6c5cb3397168075b6adc62b210e', '01727d133efbbdb37bda9938eacb45526b388746c3e92081491b2b07e0ae2041'), 'campaigns/osfond_depth_decision/campaign.py': ('757ce4afe90d42b9c3d01a62857be93d1361e84414ca0d77e563bf4a590a0752', '242693695e437cf0ee625a935a9ff5d5f5ccaefad54222af1836d47904f09a04'), 'analysis/osfond_adaptive_depth.py': ('5baf845ad64518271f3b8ed4435713c45fb6b7c0f669c8d7f795445889e4cef6', '836f5e8766332fa53610987ae5fafbfcb14d3316cbf5f822f6bdb24af165e43f'), 'experiment_support/osfond_depth_decision.py': ('dc67ceb3024af19aff39a9e3d02c8e9ec29805f0cf198cdd537dadcbb59ca3ff', 'adaf194b3764c628ff8b186bc8e5025ad8e2fdfec362bdedecbf21beefbbc49f')}


def load(run):
    if json.loads((run/'status.json').read_text())['state']!='finished':raise ValueError('Run unfinished')
    return json.loads((run/'manifest.json').read_text()),json.loads((run/'report.json').read_text())['records']


def compare(screen,check,confirmation):
    a,old=load(screen);b,new=load(check);c,_=load(confirmation)
    if (a['campaign'],a['version'])!=('osfond_depth_decision','1'):raise ValueError('Wrong original screen')
    if (b['campaign'],b['version'])!=('osfond_depth_validation','1'):raise ValueError('Wrong broad check')
    if (c['campaign'],c['version'],c['profile'])!=('osfond_depth_decision','2','confirmation'):raise ValueError('Wrong confirmation')
    if a['profile']!='screen' or b['profile']!='broad-check':raise ValueError('Wrong profile')
    for key in ('input_sha256','workers','memory_kb','timeout_seconds','cooperative_whole_job_seconds',
                'native','translator','packages','python','grounder','budget_semantics','utility_seed'):
        if a[key]!=b[key]:raise ValueError('Comparison conditions differ: '+key)
    changed={}
    for path in a['source_sha256'].keys() & b['source_sha256'].keys():
        pair=a['source_sha256'][path],b['source_sha256'][path]
        if pair[0]!=pair[1]:
            if tuple(ADAPTER_PAIRS.get(path,()))!=pair:raise ValueError('Unreviewed source change: '+path)
            changed[path]=pair
    query=lambda r:(r['domain'],r['original_instance'],r['budget'])
    if {query(r) for r in old}!={query(r) for r in new}:raise ValueError('Query sample differs')
    configs=('fixed2','fixed4','fixed6','call-quota32-max6','call-quota256-max6')
    summary,pairs=summarize(old+new,heuristics=configs)
    confirmation_keys={query(r) for r in c['jobs']}
    outside=[r for r in old+new if query(r) not in confirmation_keys]
    outside_summary,_=summarize(outside,heuristics=configs)
    result=depth_summary(old+new)
    result.update(summary=summary,outside_confirmation=outside_summary,comparisons=pairs,
        reports={str(p/'report.json'):hashlib.sha256((p/'report.json').read_bytes()).hexdigest() for p in (screen,check)},
        reviewed_source_changes=changed,
        analysis_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        note='Same local host, single observations; targeted confirmation is separate. No holdout claim.')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('screen',type=Path);parser.add_argument('check',type=Path);parser.add_argument('confirmation',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    result=compare(args.screen,args.check,args.confirmation)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(summary=result['summary'],outside_confirmation=result['outside_confirmation']),indent=2))

if __name__=='__main__':main()
