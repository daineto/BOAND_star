"""Compare independently replayed PRP policies with complete BOAND fronts."""
import argparse
import json
from pathlib import Path

from analysis.comparison_support import cost_set,search_complete,selected_results
from campaigns.journal_prp_comparison.analysis import relation,dominates
from experiment_support.campaigns import digest,load_campaign,read_instances,resolve_dataset
from .campaign import CAMPAIGN

ROOT=Path(__file__).resolve().parents[2]


def analyze(directory):
    directory=Path(directory).resolve()
    manifest=json.loads((directory/'manifest.json').read_text())
    if manifest['campaign_id']!=CAMPAIGN.campaign_id or json.loads((directory/'status.json').read_text())['state']!='finished':
        raise ValueError('Wait for execution and original-PDDL replay')
    if manifest['instance_manifest_sha256']!=digest(CAMPAIGN.instance_manifest):
        raise ValueError('Input manifest changed')
    ref_file=Path(__file__).with_name('references.json')
    if manifest['references_sha256']!=digest(ref_file):raise ValueError('References changed')
    refs={(r['domain'],r['instance']):r for r in json.loads(ref_file.read_text())['references']}
    rows,issues=[],[]
    for entry in read_instances(CAMPAIGN,manifest['profile']):
        domain,instance=entry['domain'],entry['instance'];ref=refs[domain,instance]
        if digest(ROOT/ref['definition_source'])!=ref['definition_sha256']:raise ValueError('Reference definition changed')
        folder=directory/domain/instance
        execution=json.loads((folder/'execution.json').read_text())
        validation=json.loads((folder/'validation.json').read_text())
        valid=validation.get('status')=='valid'
        pair=[validation['best'],validation['worst']] if valid else None
        quality=relation(pair,ref['front']) if valid else None
        if valid and quality not in ('on_front','dominated_by_boand'):
            issues.append({'instance':instance,'error':'PRP contradicts complete reference','costs':pair,'relation':quality})
        if digest(ROOT/ref['boand_run']/'manifest.json')!=ref['boand_manifest_sha256'] or digest(ROOT/ref['boand_validation'])!=ref['boand_validation_sha256']:
            raise ValueError('BOAND run or replay evidence changed')
        campaign=load_campaign(ref['boand_campaign'])
        native,errors=selected_results(resolve_dataset(campaign,ROOT/ref['boand_run'])[0],campaign.configurations,{(domain,instance)})
        if errors:raise ValueError(f'Malformed BOAND reference stats: {errors}')
        checks=json.loads((ROOT/ref['boand_validation']).read_text())
        boand={}
        for label in ('FD hmax','FD lmcut'):
            run=native[label,domain,instance]
            check=checks['/'.join((label,domain,instance))]
            if not search_complete(run) or cost_set(run)!=list(map(tuple,ref['front'])) or check['status']!='valid':
                raise ValueError('BOAND reference is incomplete or not replayed')
            first=run.first_solution
            boand[label]={'first_costs':[first['best'],first['worst']],'first_search_seconds':first['time'],
                          'complete_search_seconds':run.stats[-1]['time']}
        rows.append({'instance':instance,'valid_proper_policy':valid,'validation_status':validation.get('status'),
                     'replay_error':validation.get('error'),'returncode':execution.get('returncode'),
                     'termination':execution.get('termination'),'costs':pair,
                     'policy_kind':('strong_cyclic' if validation['cyclic'] else 'strong') if valid else None,
                     'quality_relation':quality,'dominating_front_points':[p for p in ref['front'] if valid and dominates(p,pair)],
                     'front':ref['front'],'prp_policy_construction_seconds':execution.get('first_policy_search_seconds') if valid else None,
                     'prp_invocation_seconds':execution.get('wall_seconds'),
                     'peak_child_rss_kb':execution.get('peak_child_rss_kb'),
                     'reachable_states':validation.get('reachable_states'),'policy_rules':validation.get('policy_rules'),
                     'boand':boand,'boand_run':ref['boand_run']})
    report={'campaign':CAMPAIGN.campaign_id,'version':CAMPAIGN.version,'profile':manifest['profile'],
            'rows':rows,'issues':issues,'manifest_sha256':digest(directory/'manifest.json'),
            'analysis_sha256':digest(Path(__file__)),'references_sha256':digest(ref_file),
            'limitations':['One PRP run per input at seed zero; no repeated timing comparison.',
                           'PRP timing bounds final-policy construction; BOAND times its first policy and full front separately.',
                           'PRP is satisficing and carries no BOAND optimality guarantee.']}
    output=directory/'comparison';output.mkdir(exist_ok=True)
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2),flush=True)
    if issues:raise ValueError('Planner quality discrepancy requires investigation')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    args=parser.parse_args();analyze(args.directory)


if __name__=='__main__':main()
