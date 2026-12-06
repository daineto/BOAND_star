"""Audit all raw sources and freeze smallest/upper-median tasks per domain."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from planner.reference_pddl import parse, prepare, typed
from planner.osfond.parsing import expression_text

ROOT=Path(__file__).resolve().parents[2]
TARGET=ROOT/'benchmarks/osfond/reference_pilot_v1'
ARCHIVE_SHA='696ee0ff7b3f2caa504b5876fedd194ac59b4b0e46e5c40593502e03396ff1f4'


def sha(data): return hashlib.sha256(data).hexdigest()


def audit(domain, problem):
    d,p=parse(domain),parse(problem)
    objects=next((s[1:] for s in p if isinstance(s,list) and s and s[0]==':objects'),[])
    heads={}
    def walk(expr):
        if isinstance(expr,list):
            if expr and isinstance(expr[0],str):heads[expr[0]]=heads.get(expr[0],0)+1
            for part in expr:walk(part)
    walk(d);walk(p)
    signature=[s if not isinstance(s,list) or not s or s[0]!='problem' else ['problem','SOURCE'] for s in p]
    init=next((s[1:] for s in p if isinstance(s,list) and s and s[0]==':init'),[])
    goal=next((s[1] for s in p if isinstance(s,list) and s and s[0]==':goal'),['and'])
    def satisfied(expr):
        if not expr or expr[0]=='and':return all(satisfied(t) for t in expr[1:])
        if expr[0]=='not':return expr[1] not in init
        if any(isinstance(t,list) for t in expr):return None
        return expr in init
    return dict(objects=len(typed(objects)), structural_sha256=sha(expression_text(signature).encode()),
                features={k:heads.get(k,0) for k in ('oneof','forall','exists','or','when',':functions',':utility',':bound')},
                initially_satisfied_goal=satisfied(goal))


def freeze(archive, target=TARGET):
    if target.exists():raise ValueError('Refusing to overwrite an existing frozen collection')
    archive=Path(archive)
    if sha(archive.read_bytes())!=ARCHIVE_SHA:raise ValueError('Uploaded archive hash differs')
    sources=[]
    with zipfile.ZipFile(archive) as z:
        for n in sorted(z.namelist()):
            if re.fullmatch(r'[^/]+/p\d+\.pddl',n):
                family,filename=n.split('/')
                sources.append((family,filename,z.read(family+'/domain.pddl'),z.read(n),
                                dict(archive_sha256=ARCHIVE_SHA,domain_member=family+'/domain.pddl',problem_member=n)))
    folder=ROOT/'benchmarks/icaps2025/frozenlake'
    for path in sorted(folder.glob('p[0-9]*.pddl')):
        sources.append(('icylake',path.name,(folder/'domain.pddl').read_bytes(),path.read_bytes(),
                        dict(domain_path='benchmarks/icaps2025/frozenlake/domain.pddl',
                             problem_path=str(path.relative_to(ROOT)))))
    records=[]; payloads={}
    for family,filename,domain,problem,origin in sources:
        row=dict(domain=family,instance=Path(filename).stem,domain_sha256=sha(domain),problem_sha256=sha(problem),
                 origin=origin,**audit(domain.decode(),problem.decode()))
        records.append(row);payloads[family,row['instance']]=domain,problem
    selected=[]; summaries={}
    for family in sorted({r['domain'] for r in records}):
        rows=sorted((r for r in records if r['domain']==family),key=lambda r:(r['objects'],r['instance']))
        unique=[];seen=set()
        for row in rows:
            if row['structural_sha256'] not in seen:
                unique.append(row);seen.add(row['structural_sha256'])
        if len(unique)<2:raise ValueError('Not enough distinct tasks')
        summaries[family]=dict(numbered_sources=len(rows),structurally_unique=len(unique),
                               duplicate_sources=len(rows)-len(unique))
        for role,index in (('smallest',0),('upper-median',len(unique)//2)):
            row=dict(unique[index],selection_role=role,selection_index=index)
            selected.append(row)
    target.mkdir(parents=True)
    def write(path,data):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            if path.read_bytes()!=data:raise ValueError('Conflicting shared domain')
        else:path.write_bytes(data)
        return str(path.relative_to(ROOT))
    for row in selected:
        family,instance=row['domain'],row['instance']
        domain,problem=payloads[family,instance]
        base=target/family
        row['domain_path']=write(base/'domain.pddl',domain)
        row['problem_path']=write(base/'instances'/f'{instance}.pddl',problem)
        try:
            det,ref,translation=prepare(domain.decode(),problem.decode())
            detbytes,refbytes=det.encode(),ref.encode()
            row['reference_domain_path']=write(base/'reference'/f'domain-{sha(detbytes)[:16]}.pddl',detbytes)
            row['reference_problem_path']=write(base/'reference'/'instances'/f'{instance}.pddl',refbytes)
            row['reference_domain_sha256']=sha(detbytes);row['reference_problem_sha256']=sha(refbytes)
            row['preparation']=translation
        except ValueError as error:
            row['preparation_error']=str(error)
        metadata=base/'metadata'/f'{instance}.json'
        write(metadata,(json.dumps(row,indent=2)+'\n').encode())
    manifest=dict(schema_version=1,campaign_id='osfond_reference_pilot',campaign_version='1',dataset_version='reference-pilot-v1',
                  selection='Smallest and upper median by object count then identifier, after structural deduplication within each domain.',
                  archive_sha256=ARCHIVE_SHA,domains=summaries,instances=selected)
    write(target/'selection.json',(json.dumps(manifest,indent=2)+'\n').encode())
    write(target/'source-audit.json',(json.dumps(dict(numbered_sources=len(records),sources=records,
          excluded_example='benchmarks/icaps2025/frozenlake/motivating.pddl (illustrative, not numbered)'),indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in manifest.items() if k!='instances'},indent=2))
    print('Selected',len(selected),'tasks. Preparation errors:',sum('preparation_error' in r for r in selected))
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    args=parser.parse_args();freeze(args.archive)
