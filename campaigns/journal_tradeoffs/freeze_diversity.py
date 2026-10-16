"""Explicit one-time authoring of diversity-v2 inputs; refuses overwrite."""
import json
from pathlib import Path
import tempfile
from experiment_support.benchmark_generators.frozenlake_family import generate
from experiment_support.benchmark_generators.frozenlake import DOMAIN,render
from experiment_support.campaigns import digest
from .diversity import BASE,SELECTION

ROOT=Path(__file__).resolve().parents[2]


def freeze(target,manifest,reference_file,selection=SELECTION,root=ROOT):
    if target.exists() or manifest.exists() or reference_file.exists():
        raise FileExistsError('Frozen selection already exists')
    (target/'instances').mkdir(parents=True)
    (target/'metadata').mkdir()
    shared=target/'domain.pddl';shared.write_bytes(DOMAIN.read_bytes())
    entries=[];references={}
    with tempfile.TemporaryDirectory(prefix='freeze-diversity-') as tmp:
        for identity,family,parameters,costs,reason in selection:
            folder=Path(tmp)/identity
            data=generate(folder,family,**parameters)
            if (folder/'domain.pddl').read_bytes()!=shared.read_bytes():
                raise ValueError('Diversity collection requires one identical domain')
            record=data['instances'][0]
            record['generator_instance']=record['instance']
            record['instance']=identity
            problem=target/'instances'/(identity+'.pddl')
            problem.write_text(render(record))
            record['pddl_sha256']=digest(problem)
            data['collection_transform']={'authoring_source':str(Path(__file__).relative_to(ROOT)),
                                          'sha256':digest(Path(__file__)),
                                          'operation':'Rename problem/file to stable collection identity before freezing'}
            (target/'metadata'/(identity+'.json')).write_text(json.dumps(data,indent=2)+'\n')
            entries.append({'domain':'frozenlake','instance':identity,'domain_path':str(shared.relative_to(root)),
                            'problem_path':str(problem.relative_to(root)),'domain_sha256':digest(shared),
                            'problem_sha256':digest(problem)})
            references[identity]={'family':family,'parameters':parameters,'costs':costs,'selection_reason':reason,
                                  'geometry':record,'reference_basis':'Reviewed prior pilot/calibration and family proofs; see docs/milestones/frozenlake-family-catalog.md',
                                  'resource_limited_tier':identity.startswith('hard-'),'solvable':bool(costs)}
    manifest.parent.mkdir(parents=True,exist_ok=True);reference_file.parent.mkdir(parents=True,exist_ok=True)
    manifest.write_text(json.dumps({'schema_version':1,'campaign_id':'journal_tradeoffs','dataset_version':'2-diversity',
                                    'instances':entries},indent=2)+'\n')
    reference_file.write_text(json.dumps({'definition':2,'cost_encoding':'999999 means infinite worst cost',
                                         'instances':references},indent=2)+'\n')


def main():
    freeze(ROOT/'benchmarks/journal_tradeoffs/diversity_v2',BASE/'diversity-instances.json',
           BASE/'diversity-references.json')


if __name__=='__main__':main()
