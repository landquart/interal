"""Transactional replay of the exact approved-parent German PON competitor scopes."""
import argparse,contextlib,hashlib,json,os,shutil,sqlite3,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
LOCK='a16a56a2d2c6406a2a85d68e52ee5672317a3e404c1259c635b2662c648518c2'
RANK=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'

def ck(cond,msg):
    if not cond: raise ValueError(msg)
def sha_file(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def sha(p):return hashlib.sha256(p.encode()).hexdigest()
def canon(p):return json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def one(db,query,args):
    v=db.execute(query,args).fetchall();ck(len(v)==1,('missing/duplicate scope',query,args));return v[0]

def lock():
    p=D/'de-pon-two-typed-routes-locked.json';ck(sha_file(p)==LOCK,'wrong evidence lock')
    return json.loads(p.read_bytes())

def plan(db,lane):
    li=lock(); ll=li['lanes'][lane]; source=li['source_model']
    for m,h in ll['expected_models'].items():
        ck(sha(one(db,'select payload from model where id=?',(m,))[0])==h,('model independently changed',m))
    for route in ll['routes']:
        w=route['ref'].split('\t')[0]
        scope=li['scope_paths'][w]['scope']; dest=route['destination_model']
        z=one(db,'select m.payload,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(scope,))
        ck((sha(z[0]),*z[1:])==(route['parent_scope_sha256'],li['scope_paths'][w]['sense'],dest),('approved parent changed',w))
        u=one(db,'select legacy_model,child_model,payload from stage643_owner_postroot_batch_scope_route where scope=?',(scope,))
        ck((u[0],u[1],sha(u[2]))==(source,dest,route['owner_postroot_parent_ledger_sha256']),('prior owner rule changed',w))
    old=[]; done=[]; writes=[]
    for t in RANK:
        for m,g in ll['changed_rank_mirrors'][t].items():
            for tab,where,key,tag in [(t,'model=?',(m,),'rank'),(POOL,'rank_table=? and model=?',(t,m),'pool')]:
                p=one(db,f'select payload from {tab} where {where}',key)[0]
                h=sha(p); n=canon(g['new_'+tag])
                ck(sha(n)==g['new_'+tag+'_sha256'],'locked postimage failed')
                if h==g['old_'+tag+'_sha256']:
                    old.append((tab,key));writes.append((tab,where,key,p,n))
                elif h==g['new_'+tag+'_sha256']:done.append((tab,key))
                else:raise ValueError(('scope changed; no rebase',tab,key,h))
    ck(not(old and done),'mixed replay generations; would not write')
    for route in ll['routes']:
        ref=route['ref']; expected=route['destination_model'] if done else source
        for t in RANK:
            hits=db.execute(f"""select model
                from {t} r, json_each(r.payload,'$.open_external_competitors') j
                where model like 'stage643:model:pon:de:%' and json_extract(j.value,'$[0]')=?""",(ref,)).fetchall()
            ck(hits==[(expected,)],('competing projected PON rank owner',ref,t,hits))
            hits=db.execute(f"""select model
                from {POOL} p, json_each(p.payload,'$.recorded_competitors') j
                where rank_table=? and model like 'stage643:model:pon:de:%' and json_extract(j.value,'$[1]')=?""",(t,ref)).fetchall()
            ck(hits==[(expected,)],('competing projected PON pool owner',ref,t,hits))
    return writes

def apply(db,lane):
    db.execute('savepoint de_pon_two_scopes')
    try:
        writes=plan(db,lane)
        for t,sql,key,old,new in writes:
            n=db.execute(f'update {t} set payload=? where {sql} and payload=?',(new,*key,old)).rowcount
            ck(n==1,('failed exact compare-and-swap',t,key))
        ck(not plan(db,lane),'postimage not idempotent')
        db.execute('release de_pon_two_scopes')
        return dict(lane=lane,rows_changed=len(writes),already_applied=not writes,strict_delta=0,global_delta=0)
    except BaseException:
        db.execute('rollback to de_pon_two_scopes')
        db.execute('release de_pon_two_scopes')
        raise

def build(base,pin,lane,out):
    base=base.resolve();out=out.resolve()
    ck(not out.exists() and sha_file(base)==pin,'base pin/output invalid')
    fd,tmp=tempfile.mkstemp(prefix='.de-pon-',suffix='.sqlite',dir=out.parent);os.close(fd);tmp=Path(tmp)
    try:
        shutil.copyfile(base,tmp)
        with contextlib.closing(sqlite3.connect(tmp,isolation_level=None)) as db:
            db.execute('pragma foreign_keys=on');result=apply(db,lane)
            ck(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite integrity failed')
        ck(sha_file(base)==pin,'baseline mutated')
        result.update(base_sha256=pin,out_sha256=sha_file(tmp))
        # Never overwrite output, including races after initial check.
        os.link(tmp,out)
        return result
    finally:
        tmp.unlink(missing_ok=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('lane',choices=('less','cond'));a.add_argument('--base',required=True,type=Path);a.add_argument('--base-sha',required=True);a.add_argument('--out',required=True,type=Path)
    p=a.parse_args();print(json.dumps(build(p.base,p.base_sha,p.lane,p.out),sort_keys=True))
