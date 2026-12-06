"""Freeze every source and all-outcome preparation without solving OS queries."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile
from campaigns.osfond_reference_pilot.freeze import audit
from planner.reference_pddl import prepare
from .campaign import ARCHIVE_SHA256,SOURCE_DATASET,CAMPAIGN,SOURCE_VERSION as VERSION
ROOT = Path(__file__).resolve().parents[2]


def freeze(archive,target=None):
    target = ROOT/SOURCE_DATASET if target is None else Path(target)
    if target.exists():raise ValueError('Refusing to overwrite frozen full sources')
    archive=Path(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError('Original source archive changed')
    inputs=[]
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if re.fullmatch(r'[^/]+/p\d+\.pddl',name):
                family,filename=name.split('/')
                inputs.append((family,Path(filename).stem,z.read(family+'/domain.pddl'),z.read(name),
                    dict(archive_sha256=ARCHIVE_SHA256,domain_member=family+'/domain.pddl',problem_member=name)))
    folder=ROOT/'benchmarks/icaps2025/frozenlake'
    for problem in sorted(folder.glob('p[0-9]*.pddl')):
        inputs.append(('icylake',problem.stem,(folder/'domain.pddl').read_bytes(),problem.read_bytes(),
            dict(domain_path='benchmarks/icaps2025/frozenlake/domain.pddl',problem_path=str(problem.relative_to(ROOT)))))
    if len(inputs)!=248 or len({i[0] for i in inputs})!=14:raise ValueError('Source inventory changed')
    # Prepare in memory before writing, so unsupported language fails without a partial freeze.
    rows=[];payload={};seen={}
    for family,instance,db,pb,origin in inputs:
        row=dict(domain=family,instance=instance,origin=origin,selection_role='full-collection',
            **audit(db.decode(),pb.decode()))
        identity=(family,row['structural_sha256'])
        row['structural_duplicate_of']=seen.get(identity)
        seen.setdefault(identity,f'{family}/{instance}')
        det,ref,translation=prepare(db.decode(),pb.decode())
        row['preparation']=translation
        payload[family,instance]=dict(domain=db,problem=pb,reference_domain=det.encode(),reference_problem=ref.encode())
        rows.append(row)
    target.mkdir(parents=True)
    def write(path,content):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes()!=content:raise ValueError('Conflicting shared domain')
        path.write_bytes(content)
        return str(path.relative_to(ROOT)),hashlib.sha256(content).hexdigest()
    for row in rows:
        family,instance=row['domain'],row['instance'];base=target/family
        for key,content in payload[family,instance].items():
            path=(base/'domain.pddl' if key=='domain' else base/'instances'/f'{instance}.pddl' if key=='problem'
                else base/'reference'/f'domain-{hashlib.sha256(content).hexdigest()[:16]}.pddl' if key=='reference_domain'
                else base/'reference'/'instances'/f'{instance}.pddl')
            row[key+'_path'],row[key+'_sha256']=write(path,content)
        write(base/'metadata'/f'{instance}.json',(json.dumps(row,indent=2)+'\n').encode())
    manifest=dict(schema_version=1,campaign=CAMPAIGN,version=VERSION,dataset_version='reference-full-v1',
        archive_sha256=ARCHIVE_SHA256,selection='All 248 numbered sources; duplicates retained and marked.',
        excluded_example='benchmarks/icaps2025/frozenlake/motivating.pddl',instances=rows)
    write(target/'selection.json',(json.dumps(manifest,indent=2)+'\n').encode())
    print('Frozen',len(rows),'sources; duplicates retained:',sum(r['structural_duplicate_of'] is not None for r in rows))
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--archive',type=Path,required=True)
    freeze(parser.parse_args().archive)
