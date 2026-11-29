#!/usr/bin/env python3
"""Materialize working partitions with restricted source descriptors.
This is a convenience guard, not a security boundary: old labels are public.
"""
import argparse,collections as C,datetime,hashlib,json,os
from pathlib import Path
from split import J,R,H,dump,lines
def materialize(root,partition,split,out):
    assert split in ('development','internal_validation','archive_quarantine')
    own={r['id']:r['split'] for r in R(partition/'ownership.jsonl')}
    db=root/'rebuilt'
    manifest=J(partition/'manifest.json')
    assert manifest['independent_test_families']==[]
    for p,h in J(partition/'SHA256SUMS.json').items():assert H(partition/p)==h,p
    out.mkdir(parents=True,exist_ok=False)
    D={}
    for p in sorted(db.glob('*.jsonl')):
        if p.stem in ('sources','spelling_index'):continue
        D[p.stem]=[r for r in R(p) if own[r['id']]==split]
    # Keep effective decisions separate, retaining all original records intact.
    D['effective_memberships']=[r for r in R(root/'independent-decisions/effective_memberships.jsonl') if own[r['id']]==split]
    source_ids=set(); blocked=[]
    for table,rows in D.items():
        keep=[]
        for r in rows:
            references=[]
            for field in ('element_id','lexeme_id','sense_id','membership_id','model_id','correspondence_id','family_id','family_label_id','mapped_current_family_id','source_id','frequency_id','evidence_ids','candidate_membership_ids','example_membership_ids'):
                v=r.get(field)
                references.extend(k for k in (v if isinstance(v,list) else [v]) if k)
            external=[k for k in references if own.get(k) not in (split,'shared_source_metadata')]
            if external:
                # The original record remains in immutable source; never
                # silently rewrite a cross-quarantine assertion.
                blocked.append({'table':table,'id':r['id'],'cross_scope_ids':external})
                continue
            def refs(x):
                if isinstance(x,dict):
                    for k,v in x.items():
                        if k=='source_id' and isinstance(v,str):source_ids.add(v)
                        else:refs(v)
                elif isinstance(x,list):
                    for v in x:refs(v)
            refs(r);keep.append(r)
        D[table]=keep
    D['sources']=[r for r in R(db/'sources.jsonl') if r['id'] in source_ids or r['kind']=='frequency_list']
    assert all(r['id'] in own for r in D['sources'])
    D['spelling_index']=[]
    for r in R(db/'spelling_index.jsonl'):
        ids=[k for k in r['lexeme_ids'] if own[k]==split]
        if ids:D['spelling_index'].append({**r,'lexeme_ids':ids})
    coverage=[r for r in J(db/'coverage.json') if own[r['family_id']]==split]
    for r in coverage:assert all(own[k]==split for k in r['membership_ids'])
    dump(out/'coverage.json',coverage)
    for table,rows in sorted(D.items()):lines(out/(table+'.jsonl'),rows)
    # Check all scoped links after removing cross-quarantine records.
    scoped={r['id'] for t,rr in D.items() if t!='spelling_index' for r in rr}
    for t,rr in D.items():
        for r in rr:
            for field in ('element_id','lexeme_id','sense_id','membership_id','model_id','correspondence_id','family_id','family_label_id','mapped_current_family_id','source_id','frequency_id','evidence_ids','candidate_membership_ids','example_membership_ids'):
                v=r.get(field)
                for k in (v if isinstance(v,list) else [v]):
                    if k:assert k in scoped,(t,field,k)
    assert len(D['memberships'])==len(D['effective_memberships'])
    assert {r['id'] for r in D['memberships']}==set(J(partition/(split+'-membership-ids.json')))
    dump(out/'projection.json',{'split':split,'source_lock_sha256':manifest['source_lock_sha256'],'manifest_sha256':H(partition/'manifest.json'),'scientific_gold':False,'blind':False,
        'counts':{k:len(v) for k,v in D.items()},'withheld_cross_scope_assertions':blocked,'source_descriptors':'only referenced and frequency metadata; global original DOCX and document_parts excluded',
        'labels_status':'working claims, not scientific labels; archive exclusions not negative examples'})
    dump(out/'SHA256SUMS.json',{p.name:H(p) for p in sorted(out.iterdir()) if p.is_file()})
def log_access(log,role,split,manifest,actor):
    # Local hash chain detects accidental edits only; independent owner must
    # retain signed receipts in access-controlled storage for true blind test.
    prior='0'*64
    if log.exists():
        for line in log.read_text().splitlines():
            x=json.loads(line);h=x.pop('record_sha256')
            assert x['previous_sha256']==prior
            assert hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()==h
            prior=h
    row={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actor':actor,'role':role,'split':split,'manifest_sha256':H(manifest),'previous_sha256':prior}
    row['record_sha256']=hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    with log.open('a',encoding='utf-8') as f:f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
def main():
    a=argparse.ArgumentParser()
    for k in ('checkpoint','partition','output','access-log'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--split',choices=['development','internal_validation','archive_quarantine'],required=True)
    a.add_argument('--role',choices=['developer','evaluator','archivist'],required=True)
    a.add_argument('--actor',required=True);x=a.parse_args()
    allowed={'developer':{'development'},'evaluator':{'development','internal_validation'},'archivist':{'archive_quarantine'}}
    if x.split not in allowed[x.role]:raise SystemExit('Access denied by work-split policy (not an OS security boundary).')
    log_access(x.access_log,x.role,x.split,x.partition/'manifest.json',x.actor)
    materialize(x.checkpoint,x.partition,x.split,x.output)
if __name__=='__main__':main()
