"""Reconcile D407 and ET1.1 in an isolated development database. No source updates."""
import hashlib, json, sqlite3, sys, os
from collections import Counter, defaultdict
from pathlib import Path

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def dump(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def possible(bounds):
    if not bounds: return []
    assert all(0<=a<=b<=100 for a,b in bounds.values())
    floor=max(a for a,b in bounds.values())
    return sorted(k for k,(a,b) in bounds.items() if b>=floor)

def restore(c,src):
    q=c.execute
    def load(name):
        p=src/(name+'.jsonl')
        assert sha(p)==locks[p.name]
        rows=list(map(json.loads,p.open()))
        result={x['id']:x for x in rows}
        assert len(rows)==len(result)
        return result
    locks=json.loads((src/'SHA256SUMS.json').read_text())
    fam,lex,sense,mem,models=map(load,['families','lexemes','senses','memberships','models'])
    assert (len(fam),len(mem),len(models))==(140,13240,4362)
    assert set(models)=={i for i,p in q('select * from archive_group')}
    assert {k:m['lexeme_id'] for k,m in mem.items()}==dict(q("select id,lexeme_id from ipm_scope where kind='archive'"))
    freq={i:(lang,w,lo,hi) for i,lang,w,lo,hi in q('select id,language,word,F_lower,F_upper from ipm_lexeme')}
    current={i:(l,s,f,lang) for i,l,s,f,lang in q('select id,lexeme_id,sense_id,family,language from membership')}
    active={x[2] for x in current.values()}
    import base64,gzip
    raw=gzip.decompress(base64.b64decode(Path(__file__).with_name('split.b64').read_bytes(),validate=True))
    assert hashlib.sha256(raw).hexdigest()=='d68b01a779ffce0395a89c77dcdb629609a908449fa9891aad60885bbb56f12c'
    lock=json.loads(raw)
    allowed=set(lock['families'])
    ids={'et11:membership:'+str(n) for n in lock['memberships']}
    assert allowed==active.intersection(fam) and len(allowed)==112
    assert len(ids)==7651 and ids<=mem.keys()
    assert all(not i.startswith('et11:') or i in ids for i in current)
    assert not {mem[i]['lexeme_id'] for i in mem.keys()-ids}.intersection(x[0] for x in current.values())
    suspended={x[0] for x in q('select * from suspended_experimental_binding')}
    assert suspended==set(current)-{i for i, in q('select membership_id from binding')}
    q('create table d414_family(id text primary key, form text, target text, archive_only integer)')
    q('create table d414_history(id text primary key, family text, language text, lexeme text, word text, pos text, sense text, gloss text, role text, old_model text, disposition text, source_row integer)')
    q('create table d414_archive_rank(model text primary key, family text, language text, possible_ids text, recorded_leader text, current_model_certified integer check(current_model_certified=0))')
    for k,f in sorted(fam.items()):
        if k not in allowed: continue
        q('insert into d414_family values(?,?,?,?)',(k,f['source_family_id'],f['meaning'],0))
    buckets=defaultdict(dict)
    stats=Counter()
    for i,m in sorted(mem.items()):
        if i not in ids: continue
        l=m['lexeme_id'];s=m['sense_id'];f=m['family_id'];lang=lex[l]['language'];model=m['model_id']
        assert sense[s]['lexeme_id']==l and freq[l][0]==lang
        if i in current:
            assert current[i][0]==l and current[i][3]==lang
        if m['status']=='working_included':
            assert f in fam and m['source_status']=='confirmed'
            assert f in allowed
            status='archive_unlinked'
            if i in current:
                assert current[i][2:]==(f,lang)
                status='suspended' if i in suspended else 'linked'
            if model:
                assert (models[model]['family_id'],models[model]['language'])==(f,lang)
                if i not in suspended: buckets[model][l]=freq[l][2:]
        else:
            assert m['status']=='excluded_from_working_register'
            status='later_independent_decision' if i in current else 'not_in_working_register'
        stats[status]+=1
        q('insert into d414_history values(?,?,?,?,?,?,?,?,?,?,?,?)',(i,f,lang,l,lex[l]['original_spelling'],lex[l]['pos'],s,sense[s]['gloss'],m['role'],model,status,m['locator']['row']))
    for k,m in sorted(models.items()):
        if m['family_id'] not in allowed: continue
        ids=possible(buckets[k])
        q('insert into d414_archive_rank values(?,?,?,?,?,0)',(k,m['family_id'],m['language'],dump(ids),ids[0] if len(ids)==1 else None))
    assert sum(stats.values())==7651 and q('select count(*) from d414_archive_rank').fetchone()==(3512,)
    return stats

def review(c):
    q=c.execute
    q('create table d414_scope(census_id text, slot integer, family text, language text, reference text, source text, status text, model text, primary key(census_id,slot))')
    census={k:json.loads(p) for k,p in q('select * from stage643_v181_reconciled_census')}
    bykey=defaultdict(list)
    for cid,slot,ref,raw,_,base,old,gloss,reviewed,status in q('select * from stage643_v406_reviewed_scope_formation order by census_id,source_slot'):
        a=census[cid]
        assert a['reference']==ref
        k=(a['family'],a['language'],ref)
        model=None if status=='owner_excluded_reviewed_scope' else reviewed or base
        source=json.loads(raw)['source']
        q('insert into d414_scope values(?,?,?,?,?,?,?,?)',(cid,slot,*k,dump(source),status,model))
        bykey[k].append((cid,slot,status,model))
    assert q('select count(*),count(model),sum(status="undecided") from d414_scope').fetchone()==(5831,4473,21)
    assert q("select count(*) from d414_scope where status='owner_excluded_reviewed_scope' and model is null").fetchone()==(1,)
    return bykey

def rank(c,bykey):
    q=c.execute
    q('create table d414_candidate(projection text,model text,lexeme text,word text,F_min real,F_max real,A_min real,A_max real,Pe_min real,Pe_max real,possible integer,origin text,primary key(projection,model,lexeme))')
    q('create table d414_rank(projection text,model text,family text,language text,leader text,state text,certified integer check(certified=0),primary key(projection,model))')
    q('create table d414_competitor(projection text,model text,ordinal integer,kind text,reference text,cap real,formation text,slots text,primary key(projection,model,ordinal))')
    totals={}
    for table,n in [('stage643_model_rank',4008),('stage643_working_rank',4009)]:
        counts=Counter();edges=Counter()
        for model,p,b in q(f'select r.model,r.payload,b.payload from {table} r join stage643_current_recorded_pool b on b.model=r.model and b.rank_table=? order by r.model',(table,)):
            row=json.loads(p);pool=json.loads(b);f=row['family'];lang=row['language']
            values={x['lexeme']:x['F'] for x in row['documented_candidates']}
            words={x['lexeme']:x['word'] for x in row['documented_candidates']}
            assert sorted(row['possible_documented_representatives'])==possible(values)
            if not values:
                assert not q('select 1 from d414_family where id=?',(f,)).fetchone()
                assert not q('select 1 from membership where family=?',(f,)).fetchone()
                counts['isolated_empty']+=1
                continue
            assert not f.startswith('et11:') or q('select 1 from d414_family where id=?',(f,)).fetchone()
            ids=possible(values)
            floor=max(lo for lo,hi in values.values())
            for l,(lo,hi) in sorted(values.items()):
                # Conditional on an applicable derivative. No nominal Di, no automatic acceptance.
                q('insert into d414_candidate values(?,?,?,?,?,?,?,?,?,?,?,?)',(table,model,l,words[l],lo,hi,0,100,0,hi,int(l in ids),'D407'))
            retained=0
            for i,(kind,ref,_,cap) in enumerate(pool['recorded_competitors']):
                if cap<floor: continue
                retained+=1
                scopes=bykey.get((f,lang,ref),[]) if kind=='external' else []
                matches=[s[:2] for s in scopes if s[3]==model]
                state=('outside_typed_census' if not scopes else 'matching_formation' if matches else
                       'incomplete' if any(not s[3] and s[2] not in ('owner_excluded_reviewed_scope','documented_deformed_root_from_target_family','documented_different_branch_from_target_family') for s in scopes)
                       else 'no_matching_recorded_formation')
                # A scope check is not sufficient to remove a whole lexical head.
                q('insert into d414_competitor values(?,?,?,?,?,?,?,?)',(table,model,i,kind,ref,cap,state,dump([s[:2] for s in scopes])))
                edges[state]+=1
            leader=ids[0] if len(ids)==1 else None
            assert leader==row['documented_representative']
            state='overlap' if not leader else 'competition' if retained else 'coverage'
            q('insert into d414_rank values(?,?,?,?,?,?,0)',(table,model,f,lang,leader,state))
            counts[state]+=1
        assert counts==dict(overlap=1758,competition=803,coverage=n-2562,isolated_empty=1)
        totals[table]=dict(counts=counts,edges=edges)
    return totals

def build(source,archive,dest,dry):
    import shutil
    assert sha(source)=='3f19f5755313e37abe5342469fa097671ea191ce5687a7115a20ea1dd5729c52'
    assert sha(archive/'SHA256SUMS.json')=='e59e99cf8c7ca2f7d278469efec77cc2646a92d4d35700490654a31be3ac9a04'
    temp=dest.with_suffix('.partial')
    assert not temp.exists() and not dest.exists()
    shutil.copyfile(source,temp)
    try:
        db=sqlite3.connect(temp)
        db.execute('pragma foreign_keys=on')
        db.execute('begin immediate')
        with db:
            stats=restore(db,archive)
            scope=review(db)
            result=rank(db,scope)
            def guard(action,name,*args):
                if action in (sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE,sqlite3.SQLITE_INSERT):return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            db.set_authorizer(guard)
            assert db.execute('select count(*),sum(ipm_upper is null) from ipm_lexeme_source').fetchone()==(56650,116)
            assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
            assert not db.execute('pragma foreign_key_check').fetchall()
            dig=hashlib.sha256()
            for t, in db.execute("select name from sqlite_master where type='table' and name glob 'd414_*' order by name"):
                for r in db.execute('select * from '+t+' order by rowid'):
                    dig.update(dump([t,r]).encode())
            print(dump(dict(history=stats,rank=result,logical_sha256=dig.hexdigest(),certified=False)))
            if dry: db.rollback()
        db.close()
        if not dry: os.replace(temp,dest)
    finally:
        temp.unlink(missing_ok=True)

"""Export deterministic sense-level inputs without requesting or inventing ratings."""
from pathlib import Path
import collections,sqlite3,json,hashlib,sys

def dumps(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def gloss_for(mid,lid,sid,language,p,archive,intake):
    if p.get('gloss'): return 'membership.gloss',p['gloss']
    if archive: return 'et11.exact_membership_sense',archive
    if intake:
        assert (intake['lexeme_id'],intake['sense_id'],intake['language'])==(lid,sid,language)
        loci=intake.get('source_loci',[])
        packet=((p.get('source') or {}).get('published_binding') or {})
        if packet.get('source_reading') and (packet.get('id'),packet.get('sense_id'),packet.get('lexeme_id'))==(mid,sid,lid) and packet.get('source_locus') in loci:
            return 'published_binding.source_reading',packet['source_reading']
        proof=p.get('proof') or {}
        loc=proof.get('exact_authorized_scope_locus')
        if loc and loc in loci and loc[0]==language and proof.get('lemma')==intake['word']:
            slot=(proof.get('sense_slots') or {}).get(str(loc[4]))
            if slot: return 'proof.exact_authorized_scope_locus',slot
        doc=(p.get('exact_documentary_record') or {}).get('source') or {}
        if doc.get('glosses') and [language,doc.get('archive_sha256'),doc.get('line'),doc.get('raw_sha256'),doc.get('slot')] in loci:
            return 'exact_documentary_record.source',doc['glosses']
    owner=p.get('owner_decision') or {}
    if p.get('authority')=='owner_confirmed_exact_model_review' and owner.get('gloss') and p.get('sense')==sid and p.get('lexeme')==lid:
        return 'owner_decision.gloss',owner['gloss']
    return 'unresolved',None

def unpack(q):
    import base64,gzip
    blob=Path(__file__).with_name("v26.b64").read_bytes()
    raw=gzip.decompress(base64.b64decode(blob,validate=True))
    assert hashlib.sha256(raw).hexdigest()=="08ea31d2f71ebaba456fbe24b456a57a3573f54f1785c32a99d866ecafa28f31"
    expected,rows=json.loads(raw)
    fields=['id','lexeme_id','sense_id','family','language','word','source_loci','decision_id']
    identity=[json.loads(p) for p, in q('select payload from intake_identity order by id')]
    assert len(rows)==len(identity)==2133
    assert sorted(x[0] for x in rows)==list(range(1,2134))
    assert hashlib.sha256(dumps([[x.get(k) for k in fields] for x in identity]).encode()).hexdigest()==expected
    return {x['id']:v for x,v in zip(identity,rows,strict=True)}

def main(db,out):
    out.mkdir()
    q=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True).execute
    assert q('select count(*) from d414_history').fetchone()==(7651,)
    assert q('select count(*) from ipm_lexeme_source where ipm_upper is null').fetchone()==(116,)
    counts=collections.Counter()
    recovered=unpack(q)
    assert hashlib.sha256(Path(__file__).with_name('readings.json').read_bytes()).hexdigest()=='08bee4fcabab624285f527ec3031522126f9f98c07dc80c3f5a7d35cb48d8527'
    articles={r['id']:r for r in json.loads(Path(__file__).with_name('readings.json').read_text())}
    seen=set()
    with (out/'scopes.jsonl').open('w') as f:
        for i,l,s,fam,lang,p,m,h,a,w,form,target,lo,hi,keep in q("""
        select b.membership_id,m.lexeme_id,m.sense_id,m.family,m.language,m.payload,k.model,
               h.gloss,a.payload,k.word,t.form,t.target,k.F_min,k.F_max,k.possible
        from binding b join membership m on b.membership_id=m.id
        left join stage643_v313_development_model_identity_alias alias on alias.alias_model_id=b.model_id
        join d414_candidate k on k.model=coalesce(alias.canonical_model_id,b.model_id) and m.lexeme_id=k.lexeme and k.projection='stage643_model_rank'
        left join d414_family t on t.id=m.family
        left join d414_history h on h.id=m.id and h.family=m.family and h.lexeme=m.lexeme_id
          and h.sense=m.sense_id and h.language=m.language and h.disposition='linked'
        left join intake_identity a on a.id=m.id order by m.id"""):
            assert i not in seen
            seen.add(i)
            source,gloss=gloss_for(i,l,s,lang,json.loads(p),h,json.loads(a) if a else None)
            packet=json.loads(p)
            prior=recovered.get(i)
            if not gloss and prior:
                assert a and json.loads(a)['family']==fam
                source,gloss='stage642-v26',prior[1]
            if not gloss and packet['authority']=='owner_confirmed_exact_model_review':
                own=packet['original_owner_membership']
                raw=own['source_reading']
                assert own['sense_id']==s and raw['word']==w and raw['language']==lang
                source,gloss='original_owner_membership.source_reading',raw['gloss']
            # A slot number alone is never a definition.
            if isinstance(gloss,dict):
                gloss=None
                proof=packet.get('proof') or {}
                intake=json.loads(a)
                loci=intake['source_loci']
                assert len(loci)==1
                loc=loci[0]
                if proof.get('pinned_intake_loci')==loci and proof.get('raw_sha256')==loc[3] and proof.get('source_edition_sha256')==loc[1]:
                    source,gloss='pinned_intake_loci',proof['sense_slots'][str(loc[4])]
                else:
                    source='slot_only'
                    extra=articles.get(i)
                    if extra:
                        assert (extra['source'],extra['word'])==(loc,w)
                        if extra['status']=='exact_row':
                            source,gloss='kaikki_exact',extra['gloss']
            if isinstance(gloss,list) and len(gloss)==1: gloss=gloss[0]
            if gloss: assert isinstance(gloss,(str,list))
            if not target:
                assert fam in ('stage64:owner-family:don','stage64:owner-family:just','stage64:owner-family:cit')
                form=fam.split(':')[-1]
            state='bounded_out' if not keep else 'missing_target' if not target else 'missing_gloss' if not gloss else 'needs_primary_and_evidence_check'
            supplement=articles.get(i)
            if supplement:
                assert gloss is None and supplement['status']=='different_edition'
                assert len(supplement['supplemental_readings'])==1 and supplement['supplemental_readings'][0]
                state='supplement_only'
            counts[state]+=1
            r=dict(id=i,model=m,lexeme=l,sense=s,family=fam,language=lang,word=w,gloss=gloss,gloss_source=source,v26_line=prior[0] if prior else None,v26_variant=prior[1] if prior and prior[1]!=gloss else None,
                   target=target,form=form,owner_hint={'stage64:owner-family:don':'дарить','stage64:owner-family:just':'справедливый'}.get(fam),
                   supplemental=supplement,F=[lo,hi],status=state,nominal_A=None,nominal_Pe=None,
                   A=[0,100],Pe=[0,hi],automatic_acceptance=False,primary_status='unchecked',
                   swow='pending' if lang in ('en','de','es') else 'no_local_source')
            r['input_sha256']=hashlib.sha256(dumps(r).encode()).hexdigest()
            print(dumps(r),file=f)
    assert len(seen)==8188
    with (out/'family-coverage.jsonl').open('w') as f:
        for fid,form,target,arch in q('select * from d414_family order by id'):
            for lang in ('de','en','es','fr','it','ru'):
                totals=dict(q('select disposition,count(*) from d414_history where family=? and language=? group by disposition',(fid,lang)))
                print(dumps(dict(family=fid,language=lang,form=form,target=target,archive_only=bool(arch),history=totals,
                     primary_status='unchecked',active=q('select count(*) from membership m join binding b on m.id=b.membership_id where family=? and language=?',(fid,lang)).fetchone()[0])),file=f)
    assert counts==dict(bounded_out=108,needs_primary_and_evidence_check=8008,missing_target=6,supplement_only=66)
    print(dumps(counts))

def integrate(db,output,rows):
    import shutil,os
    temp=output.with_suffix('.partial')
    assert not temp.exists() and not output.exists()
    shutil.copyfile(db,temp)
    try:
        conn=sqlite3.connect(temp)
        with conn:
            conn.execute('begin immediate')
            conn.execute('create table d414_sense_input(id text primary key,model text,lexeme text,sense text,status text,payload text check(json_valid(payload)))')
            conn.execute('create table d414_family_language(family text,language text,payload text check(json_valid(payload)),primary key(family,language))')
            for line in (rows/'scopes.jsonl').open():
                r=json.loads(line)
                expected=r.pop('input_sha256')
                assert hashlib.sha256(dumps(r).encode()).hexdigest()==expected
                conn.execute('insert into d414_sense_input values(?,?,?,?,?,?)',(r['id'],r['model'],r['lexeme'],r['sense'],r['status'],line.strip()))
            for line in (rows/'family-coverage.jsonl').open():
                r=json.loads(line)
                conn.execute('insert into d414_family_language values(?,?,?)',(r['family'],r['language'],line.strip()))
            assert conn.execute('select count(*) from d414_family_language').fetchone()==(672,)
            assert conn.execute('''select count(*) from d414_sense_input d join membership m using(id)
               join binding b on m.id=b.membership_id
               left join stage643_v313_development_model_identity_alias a on a.alias_model_id=b.model_id
               where coalesce(a.canonical_model_id,b.model_id)=d.model and d.lexeme=m.lexeme_id and d.sense=m.sense_id''').fetchone()==(8188,)
            assert conn.execute('select count(*),sum(ipm_upper is null) from ipm_lexeme_source').fetchone()==(56650,116)
            assert not conn.execute('pragma foreign_key_check').fetchall()
            assert conn.execute('pragma integrity_check').fetchall()==[('ok',)]
        conn.close()
        os.replace(temp,output)
    finally:
        temp.unlink(missing_ok=True)


if __name__=='__main__':
    assert possible({'a':[1,2],'b':[2,4]})==['a','b']
    assert possible({'a':[1,1],'b':[2,3]})==['b']
    source,archive,dest=map(Path,sys.argv[1:4])
    dry='--dry-run' in sys.argv
    stage=dest.with_suffix('.stage')
    if dry:
        build(source,archive,stage,True)
    else:
        build(source,archive,stage,False)
        main(stage,dest)
        integrate(stage,dest/'interal-d414.sqlite',dest)
        stage.unlink()
