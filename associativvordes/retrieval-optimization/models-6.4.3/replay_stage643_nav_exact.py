#!/usr/bin/env python3
"""Check exact NAV archival scope, parent proof and pinned packet; apply only to the published predecessor."""
import argparse, gzip, json
from pathlib import Path
from apply_stage643_verified_increment import rows, payload_sha, run
from restore_stage643_locked_projection import LOCK, canon, require, ro, sha
PACK=Path(__file__).with_name('closeout-replay-20261206')
PIN='5ad9f685b90ea135997257380d6dadb3aad7f11000605d367ed24077441450fa'
PREDECESSOR='2c4f5b86ad297a24e39779874ca494c2c2a267c97fcde2b5e536305cc1edc221'
EXPECTED={8036,8039,8040,8041,8044,8046,8049,8054,8055,8056,8057}
def verify_packet():
    path=PACK/'nav-exact-11.jsonl.gz'
    require(sha(path)==PIN,'packet lock')
    batch=rows(path)
    require(len(batch)==11 and {int(r['scope'].rsplit(':',1)[1]) for r in batch}==EXPECTED,'exact scope census')
    for r in batch:
        require(r['family']=='et11:family:nav' and r['documented_model']==f"stage643:model:nav:{r['language']}:latin-pivot:navigo" and r['documented_first_component']=='ago:lexical_compound','model drift')
        require(r['development_only'] and r['first_component_proven'] and not any(r[k] for k in ('protected','membership_changed','frequency_transferred')),'unsafe row')
    return path,batch
def apply(index,receipt,owner,queue,out):
    path,batch=verify_packet()
    require(sha(index)==PREDECESSOR and sha(owner)==LOCK['owner_base'],'predecessor/authority lock')
    with ro(index) as db, ro(owner) as auth:
        for r in batch:
            i=r['scope']; p=r['proof']
            old=auth.execute('select status,payload from archival_diagnostic where id=?',(i,)).fetchone()
            require(old and old[0]=='derivative_working_only','admission drift')
            a=json.loads(old[1])
            require(payload_sha(a)==r['exact_identity_payload_sha256'] and a['locator']==p['exact_authorized_scope_locus'] and a['gloss']==p['archive_gloss'],'archive drift')
            require(not any(auth.execute(sql,args).fetchone() for sql,args in (('select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status=? and e.language=? and e.word=?',('excluded',r['language'],r['word'])),('select 1 from batch_owner_review where scope_id=?',(i,)),('select 1 from catalog_owner_decision_history where id=?',(i,)))),'owner boundary')
            w=db.execute('select m.payload,b.model_id,m.family,m.language from membership m join binding b on m.id=b.membership_id where m.id=?',(p['model_witness'],)).fetchone()
            require(w and w[1:]==(r['documented_model'],r['family'],r['language']) and payload_sha(json.loads(w[0]))==p['model_witness_sha256'],'witness drift')
    run(index,receipt,owner,queue,[(PIN,path)],out)
    r=json.loads((out/'receipt.json').read_text())
    require(r['new_bindings']==11 and r['new_models']==0 and r['bindings']==8162,'unexpected projection census')
    remaining=[x for x in rows(queue) if x['id'] not in set(r['new_scope_ids'])]
    (out/'remaining.jsonl.gz').write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in remaining).encode(),mtime=0))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--verify-packet',action='store_true')
    for name in ('index','receipt','owner','queue','out'): a.add_argument('--'+name,type=Path)
    p=a.parse_args()
    if p.verify_packet: verify_packet(); print('11 exact NAV rows verified')
    else:
        d=vars(p); d.pop('verify_packet')
        require(all(d.values()),'missing locked inputs')
        apply(**d)
