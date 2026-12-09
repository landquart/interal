#!/usr/bin/env python3
"""Replay V168-V181 using verified extracted appendices and exact V163.
Every output must match the published original digest; no editorial changes."""
import argparse,collections,copy,gzip,hashlib,json,pathlib,re,shutil,sqlite3,sys,types,zipfile
def req(b,msg):
    if not b: raise ValueError(msg)
def J(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def h(s): return hashlib.sha256(s.encode()).hexdigest()
def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
R=types.SimpleNamespace(PINS={'en','de','ru'})
RANK=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
BASE='7321e94b3fde4f70f58798777cc3f34ad309986a44558f676e31bfbbb7f5e448'
EXPECTED = {168: 'ca3ce8705fe1df219c9e76cfa2c7c699c973b69488c81bdc643f464409794fb7', 169: '53e5de7b0bbdeedaf2f11f452e38b0da2a7eb54469f068b21581e3d6cda78584', 171: '5cdda8834827f9317b5cbb09e2e58237391f7c3564cd165103e6c2c57a99abd7', 172: '164cc0cfba6bd91fd4b3a18283f587144c468b493f276c8bc131a6a3aede0897', 173: 'a59d2b75ed8b2600ccaca0cdb9d1ab667a893933037f7e4b73d0f3b73d5145d1', 174: 'ad6ca73dcd807d249fa81c6211802dfdd5861465a2951f29a2f6e348bd94b241', 175: '5e94424481cd9c96c6395127a1d4406ec9b4c5cda74f515a2ca676cc381b2dc6', 176: 'f06ec0e2b61184082dd35a5c9941e001967da7e10b6e21a72f229dace2f11b77', 177: 'c25c4d442e9b5bfa3179f0567d156790089ef4f38275a1023854040110e0adb8', 178: 'd2d882fd745dadf690d2f9c10b5860114d353285fdc3fb85867b982a1b832df1', 179: '4c4da6f2543f4c714123a6f399372627a3271be8f4544f0f72e9809d862f710b', 180: '05d2358fef2ec19b24b787b01e0b335d4f2c599a6970b27b4cd4e74d4ad15f52', 181: '79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff'}
COUNTS = {168: 237, 169: 6, 171: 71, 172: 6, 173: 15, 174: 76, 175: 200, 176: 6, 177: 18, 178: 16, 179: 58, 180: 26, 181: 50}
def route_plan(c,lane,version,cs):
    live={m:(f,l)for m,f,l in c.execute('select id,family,language from model')}
    stats=collections.Counter()
    archives={}
    for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
        for old,raw in c.execute('select legacy_model,payload from '+t):
            x=json.loads(raw)
            if x.get('lane')!=lane or x['legacy_model_survives']:continue
            raw=x['original_rank']['stage643_model_rank'][1];archives[old,h(raw)]=json.loads(raw)
    occ=[]
    for old,raw in c.execute(f"select model,payload from {POOL} where rank_table='stage643_model_rank' order by model"):
        q=json.loads(raw)
        if q['language'] in R.PINS:occ.append(('live',old,h(raw),q))
    for (old,ph),q in sorted(archives.items()):
        if q['language'] in R.PINS:occ.append(('archived',old,ph,q))
    props=[]
    for typ,old,ph,q in occ:
        for i,rec in enumerate(q['recorded_competitors']):
            if rec[0]!='external' or not isinstance(rec[1],str)or '\t' not in rec[1]:continue
            ck=h(J([q['language'],q['family'],rec[1]]));x=cs.get(ck)
            if not x:continue
            dest=x[f'v{version}_whole_typed_model']
            if not dest or (typ=='live' and old==dest):continue
            props.append(dict(lane=lane,kind=typ,model=old,pool_sha256=ph,ordinal=i,record=rec,language=q['language'],family=q['family'],destination=dest,census_key=ck))
    updates={};ledger={}
    def refresh(r,q):
        # The two serializations must describe exactly the same ordered pool.
        q['recorded_competitors'].sort(key=lambda z:0 if z[0]=='external'else 1 if z[0]=='internal'else 2)
        req([z[:3]for z in q['recorded_competitors']]==[['external',s,u]for s,u in r['open_external_competitors']]+[['internal',s,u]for s,u in r['open_internal_competitors']]+[['prior:'+k,s,u]for k,s,u in r['open_prior_competitors']],'rank order mismatch')
        # Match the existing recorded_pool.classify status precedence and
        # exact floor calculation (including overlapping documented candidates).
        w=r['documented_representative'];p=r['possible_documented_representatives']
        documented={x['lexeme']:x['F'] for x in r['documented_candidates']}
        floor=documented[w][0] if w else max((v[0] for v in documented.values()),default=0)
        q['representative_F_lower']=floor if w else None
        q['unbounded_or_overlapping_recorded_competitors']=[z for z in q['recorded_competitors'] if z[3]>=floor]
        status='no_confirmed_candidate' if not p else 'documented_intervals_overlap' if not w else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded' if q['unbounded_or_overlapping_recorded_competitors'] else 'unique_in_documented_and_current_recorded_pool'
        q['status']=status
        q['strict_recorded_representative']=w if status=='unique_in_documented_and_current_recorded_pool' else None
        r[KEY]=q['strict_recorded_representative'];r['current_recorded_pool_status']=status
    for v in sorted(props,key=lambda x:(x['kind']!='live',x['model'],x['ordinal'],x['pool_sha256'])):
        old,new,rec=v['model'],v['destination'],v['record'];tmp={};valid=True;duplicate=[]
        req(live.get(new)==(v['family'],v['language']),'rank scope')
        for t in RANK:
            for m in ([old,new]if v['kind']=='live' else [new]):
                r0=c.execute(f'select payload from {t} where model=?',(m,)).fetchone();p0=c.execute(f'select payload from {POOL} where model=? and rank_table=?',(m,t)).fetchone()
                if not r0 or not p0:valid=False;break
                r,q=updates.get((t,m),(json.loads(r0[0]),json.loads(p0[0])));tmp[t,m]=copy.deepcopy((r,q))
                if r.get('coverage_complete')or r.get('global_certified')or q.get('global_certified'):valid=False
                if v['kind']=='live' and m==old and (q['recorded_competitors'].count(rec)!=1 or r['open_external_competitors'].count(rec[1:3])!=1):valid=False
                if m==new:
                    same=[z for z in q['recorded_competitors']if z[:2]==rec[:2]]
                    if same and same!=[rec]:valid=False
                    duplicate.append(bool(same))
        if not valid or len(set(duplicate))!=1:
            v['status']='rank_scope_or_bound_conflict'
        elif v['kind']=='archived' and duplicate[0]:
            v['status']='already_restored_exact_record'
        else:
            for t in RANK:
                if v['kind']=='live':
                    r,q=tmp[t,old];r['open_external_competitors'].remove(rec[1:3]);q['recorded_competitors'].remove(rec)
                if not duplicate[0]:
                    r,q=tmp[t,new];r['open_external_competitors'].append(rec[1:3]);q['recorded_competitors'].append(rec)
            for k,(r,q) in tmp.items():
                refresh(r,q);updates[k]=r,q
            v['status']='live_duplicate_removed' if duplicate[0]else 'live_rerouted' if v['kind']=='live'else 'archived_restored'
        ledger[h(J(v))]=v
        stats[v['language'],v['status']]+=1
    return ledger,updates,stats

def allslots(cs,supp):
    d={}
    for ck,x in cs.items():
        for s in x['slots']:
            key=ck,tuple(s['source']);req(key not in d,'duplicate primary scope')
            d[key]=(x['language'],x['family'],x['reference'],s)
    for k,x in supp.items():
        s=x['slot'];key=x['census_key'],tuple(s['source']);req(key not in d,'duplicate supplemental scope')
        d[key]=(x['language'],x['family'],x['reference'],s)
    return d

def load(c,v):
    return [{k:json.loads(raw) for k,raw in c.execute(f'select id,payload from stage643_v{v}_{s}')} for s in ('reconciled_census','supplementary_review')]

def main(p):
    base=p/'v163-less.sqlite'
    req(digest(base)==BASE,'V163 SHA')
    with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        b=allslots(*load(c,163))
    with sqlite3.connect(p/'appendices/RECOVERED_ONLY.sqlite') as c:
        finalcs,finalsp=load(c,181)
        exact={n:list(c.execute(f'select id,payload from {n} order by id')) for n, in c.execute("select name from sqlite_master where name like 'stage643_v181_%'")}
    req(len(exact)==5,'five final appendices')
    t=allslots(finalcs,finalsp)
    req(set(b)==set(t) and len(t)==6179,'scope drift')
    changes={k:(b[k],t[k]) for k in b if b[k][3]['status']!=t[k][3]['status']}
    req(len(changes)==785 and all(x[0][3]['status']=='undecided' and x[1][3]['status']=='documented_formation_admission_separate' and x[1][3]['proofs'] for x in changes.values()),'decision drift')
    per=collections.Counter(); versions={}
    for k,(old,new) in changes.items():
        s=new[3];vs=[v for v in COUNTS if f'v{v}_route_id' in s]
        req(len(vs)==1,'ambiguous decision version')
        v=vs[0];req(s[f'v{v}_route_id']==h(J([*new[:3],s['source']])),'decision route ID mismatch')
        per[v]+=1;versions[k]=v
    req(dict(per)==COUNTS,'version counts drift')
    with zipfile.ZipFile(p/'Interal_V181_replay.zip') as z:
        qb=z.read('v181/remaining.jsonl.gz')
        req(hashlib.sha256(qb).hexdigest()=='b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae','wrong queue')
        q=[json.loads(line) for line in gzip.decompress(qb).splitlines()]
    req({(x['census_key'],tuple(x['slot']['source'])):(x['language'],x['family'],x['reference'],x['slot']) for x in q}=={k:v for k,v in t.items() if v[3]['status']=='undecided'} and len(q)==551,'queue drift')
    print(J({'scopes':len(t),'recovered_decisions':len(changes),'remaining':len(q),'counts':dict(per)}),flush=True)
    prev=base
    for v in COUNTS:
        cs=copy.deepcopy(finalcs);sp=copy.deepcopy(finalsp);pr={}
        for ck,x in cs.items():
            for f in list(x):
                m=re.fullmatch(r'v(\d+)_whole_typed_model',f)
                if m and int(m[1])>v:del x[f]
            for i,s in enumerate(x['slots']):
                k=ck,tuple(s['source'])
                if k in versions:
                    if versions[k]>v:x['slots'][i]=copy.deepcopy(b[k][3])
                    elif versions[k]==v:pr[s[f'v{v}_route_id']]=s['proofs'][0]
        for x in sp.values():
            s=x['slot'];k=x['census_key'],tuple(s['source'])
            if k in versions:
                if versions[k]>v:x['slot']=copy.deepcopy(b[k][3])
                elif versions[k]==v:pr[s[f'v{v}_route_id']]=s['proofs'][0]
        req(len(pr)==COUNTS[v],'proof count')
        with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
            led,updates,_=route_plan(c,'less',v,cs)
        plan=[('reconciled_census',cs),('supplementary_review',sp),('exact_donor_and_scope_proofs',pr),('documented_prefix_candidates',{}),('comparison_routes',led)]
        nxt=p/f'v{v}-less.sqlite'
        if nxt.exists():
            req(digest(nxt)==EXPECTED[v],'existing checkpoint SHA')
        else:
            tmp=nxt.with_suffix('.tmp');req(not tmp.exists(),'stale temp')
            shutil.copyfile(prev,tmp)
            with sqlite3.connect(tmp) as c:
                c.execute('pragma foreign_keys=on');c.execute('begin immediate')
                for suffix,dd in plan:
                    name=f'stage643_v{v}_{suffix}'
                    c.execute(f'create table {name}(id text primary key,payload text not null) without rowid')
                    c.executemany(f'insert into {name} values (?,?)',[(k,J(val)) for k,val in sorted(dd.items())])
                for (tab,m),(r,q) in sorted(updates.items()):
                    c.execute(f'update {tab} set payload=? where model=?',(J(r),m))
                    c.execute(f'update {POOL} set payload=? where rank_table=? and model=?',(J(q),tab,m))
                req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
                c.commit()
            actual=digest(tmp);req(actual==EXPECTED[v],f'V{v} SHA mismatch {actual}')
            tmp.rename(nxt)
        print(J({'version':v,'sha256':EXPECTED[v],'proofs':COUNTS[v]}),flush=True)
        if prev!=base:prev.unlink()
        prev=nxt
    with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        for name,rows in exact.items():
            req(list(c.execute(f'select id,payload from {name} order by id'))==rows,'original page table mismatch '+name)
        req(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'final SQLite validation')
    print(J({'verified_original_sha256':digest(prev),'sqlite_integrity':'ok','exact_final_appendices_verified':len(exact)}),flush=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
