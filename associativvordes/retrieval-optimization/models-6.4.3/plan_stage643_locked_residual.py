#!/usr/bin/env python3
"""Prioritize exact outstanding scopes without interpreting a lead as proof."""
import argparse, collections, gzip, hashlib, json
from pathlib import Path
from restore_stage643_locked_projection import canon, ro

def read(path):
    with gzip.open(path,'rt',encoding='utf-8') as stream:
        return [json.loads(line) for line in stream]

def run(index, queue, impact, owner, out):
    counts=collections.Counter()
    groups=collections.defaultdict(list)
    db=ro(index)
    archive=ro(owner)
    impacts={r['scope']:r for r in read(impact)}
    identities={i:json.loads(p) for i,p in db.execute('select id,payload from intake_identity')}
    protected={i for i, in db.execute('select id from residual')}
    bound={i for i, in db.execute('select membership_id from binding')}
    profile={i:[lo,hi] for i,lo,hi in db.execute('select id,F_lower,F_upper from ipm_lexeme')}
    records=[]
    for r in read(queue):
        i=r['id']; assert i not in bound and i in impacts
        identity=identities.get(i,{})
        loc=[]
        lock=[]
        if r['authority']=='owner_model_reviewed_conflict':
            lane='documentary_conflict'
        elif i in protected:
            lane='protected'
        elif identity.get('source_loci'):
            valid=[x for x in identity['source_loci'] if isinstance(x,list) and len(x)==5]
            loc=sorted(valid,key=canon)
            lane='recover_exact_intake_article' if loc else 'missing_intake_locus'
        else:
            lane='locate_exact_archive_reading'
            a=archive.execute('select payload from archival_diagnostic where id=?',(i,)).fetchone()
            if a:
                raw=json.loads(a[0])
                # Keep the original citations as source leads, never as new evidence.
                lock=[raw[k] for k in ('sources','source_loci','formal_chain') if raw.get(k)]
        details=impacts[i]
        row={'scope':i,'family':r['family'],'language':r['language'],'lexeme':r['lexeme'],'word':r['word'],
             'admission_authority':r['authority'],'lane':lane,'F_profile':profile.get(r['lexeme'],[0,100]),
             'competitive_models':r.get('competitive_models',[]),'known_model_comparison':details,
             'top5_global_impact_unresolved':True,'exact_source_loci':loc,'archive_source_leads':lock}
        records.append(row); counts[lane]+=1
        for x in loc:
            groups[canon(x[:4])].append(i)
    assert len(records)==len(impacts)==len({r['scope'] for r in records})
    byid={r['scope']:r for r in records}
    requests=[]
    for key, ids in groups.items():
        ids=sorted(set(ids))
        open_count=sum(byid[i]['known_model_comparison']['open']>0 for i in ids)
        requests.append({'exact_article':json.loads(key),'scopes':ids,'open_impacts':open_count})
    requests.sort(key=lambda r:(-r['open_impacts'],-len(r['scopes']),canon(r['exact_article'])))
    records.sort(key=lambda r:(r['language'],r['family'],r['scope']))
    result={'scope_count':len(records),'lanes':dict(counts),'exact_intake_requests':len(requests),
            'shared_article_requests':sum(len(r['scopes'])>1 for r in requests),
            'distinct_scopes_with_intake_article':len({i for r in requests for i in r['scopes']}),
            'notes':['No memberships, models or IPM changed.','Only observed representative comparisons are classified. No assumption of index completeness.']}
    body=canon({'receipt':result,'scopes':records,'article_requests':requests}).encode()+b'\n'
    with out.open('xb') as f:f.write(gzip.compress(body,mtime=0))
    print(canon(result|{'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('index','queue','impact','owner','out'):a.add_argument('--'+key,type=Path,required=True)
    run(**vars(a.parse_args()))
