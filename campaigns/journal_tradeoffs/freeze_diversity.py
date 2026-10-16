"""Explicit one-time authoring of diversity-v2 inputs; refuses overwrite."""
import json
import hashlib
from pathlib import Path
from experiment_support.benchmark_generators.frozenlake_family import generate
from experiment_support.benchmark_generators.frozenlake import render
from experiment_support.campaigns import digest
from .diversity import BASE,SELECTION

ROOT=Path(__file__).resolve().parents[2]


def main():
    target=ROOT/'benchmarks/journal_tradeoffs/diversity_v2'
    manifest=BASE/'diversity-instances.json'
    if target.exists() or manifest.exists():raise FileExistsError('Frozen selection already exists')
    entries=[];references={}
    for identity,family,parameters,costs,reason in SELECTION:
        folder=target/identity
        data=generate(folder,family,**parameters)
        record=data['instances'][0]
        old_problem=folder/(record['instance']+'.pddl')
        record['generator_instance']=record['instance']
        record['instance']=identity
        problem=folder/(identity+'.pddl')
        problem.write_text(render(record))
        if old_problem != problem:old_problem.unlink()
        record['pddl_sha256']=digest(problem)
        data['collection_transform']={'authoring_source':str(Path(__file__).relative_to(ROOT)),
                                      'sha256':digest(Path(__file__)),
                                      'operation':'Rename problem/file to stable collection identity before freezing'}
        (folder/'generation.json').write_text(json.dumps(data,indent=2)+'\n')
        entries.append({'domain':'frozenlake','instance':identity,'domain_path':str((folder/'domain.pddl').relative_to(ROOT)),
                        'problem_path':str(problem.relative_to(ROOT)),'domain_sha256':digest(folder/'domain.pddl'),
                        'problem_sha256':digest(problem)})
        references[identity]={'family':family,'parameters':parameters,'costs':costs,'selection_reason':reason,
                              'geometry':record,'reference_basis':'Reviewed prior pilot/calibration and family proofs; see docs/milestones/frozenlake-family-catalog.md',
                              'resource_limited_tier':identity.startswith('hard-'),'solvable':bool(costs)}
    manifest.write_text(json.dumps({'schema_version':1,'campaign_id':'journal_tradeoffs','dataset_version':'2-diversity',
                                    'instances':entries},indent=2)+'\n')
    (BASE/'diversity-references.json').write_text(json.dumps({'definition':2,'cost_encoding':'999999 means infinite worst cost',
                                                          'instances':references},indent=2)+'\n')


if __name__=='__main__':main()
