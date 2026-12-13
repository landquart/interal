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
    missing=set(fam)-active
    assert len(missing)==28
    suspended={x[0] for x in q('select * from suspended_experimental_binding')}
    assert suspended==set(current)-{i for i, in q('select membership_id from binding')}
    q('create table d411_family(id text primary key, form text, target text, archive_only integer)')
    q('create table d411_history(id text primary key, family text, language text, lexeme text, word text, pos text, sense text, gloss text, role text, old_model text, disposition text, source_row integer)')
    q('create table d411_archive_rank(model text primary key, family text, language text, possible_ids text, recorded_leader text, current_model_certified integer check(current_model_certified=0))')
    for k,f in sorted(fam.items()):
        q('insert into d411_family values(?,?,?,?)',(k,f['source_family_id'],f['meaning'],int(k in missing)))
    buckets=defaultdict(dict)
    stats=Counter()
    for i,m in sorted(mem.items()):
        l=m['lexeme_id'];s=m['sense_id'];f=m['family_id'];lang=lex[l]['language'];model=m['model_id']
        assert sense[s]['lexeme_id']==l and freq[l][0]==lang
        if i in current:
            assert current[i][0]==l and current[i][3]==lang
        if m['status']=='working_included':
            assert f in fam and m['source_status']=='confirmed'
            status='archive_only_family' if f in missing else 'archive_unlinked'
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
        q('insert into d411_history values(?,?,?,?,?,?,?,?,?,?,?,?)',(i,f,lang,l,lex[l]['original_spelling'],lex[l]['pos'],s,sense[s]['gloss'],m['role'],model,status,m['locator']['row']))
    assert stats['archive_only_family']==1736
    for k,m in sorted(models.items()):
        ids=possible(buckets[k])
        q('insert into d411_archive_rank values(?,?,?,?,?,0)',(k,m['family_id'],m['language'],dump(ids),ids[0] if len(ids)==1 else None))
    assert q('select count(*) from d411_archive_rank r join d411_family f on f.id=r.family where f.archive_only').fetchone()==(850,)
    return stats

def review(c):
    q=c.execute
    q('create table d411_scope(census_id text, slot integer, family text, language text, reference text, source text, status text, model text, primary key(census_id,slot))')
    census={k:json.loads(p) for k,p in q('select * from stage643_v181_reconciled_census')}
    bykey=defaultdict(list)
    for cid,slot,ref,raw,_,base,old,gloss,reviewed,status in q('select * from stage643_v406_reviewed_scope_formation order by census_id,source_slot'):
        a=census[cid]
        assert a['reference']==ref
        k=(a['family'],a['language'],ref)
        model=None if status=='owner_excluded_reviewed_scope' else reviewed or base
        source=json.loads(raw)['source']
        q('insert into d411_scope values(?,?,?,?,?,?,?,?)',(cid,slot,*k,dump(source),status,model))
        bykey[k].append((cid,slot,status,model))
    assert q('select count(*),count(model),sum(status="undecided") from d411_scope').fetchone()==(5831,4473,21)
    assert q("select count(*) from d411_scope where status='owner_excluded_reviewed_scope' and model is null").fetchone()==(1,)
    return bykey

def rank(c,bykey):
    q=c.execute
    q('create table d411_reviewed_candidate(model text, membership_id text references d411_history(id), evidence text, primary key(model,membership_id))')
    target='stage643:model:serv:fr:native-suffix:instrument_or_material:-iette'
    member='et11:membership:10608'
    assert q('select word,pos,family,lexeme,sense,disposition from d411_history where id=?',(member,)).fetchone()==('serviette','noun','et11:family:serv','et11:lexeme:10608','et11:sense:10608','archive_only_family')
    q('insert into d411_reviewed_candidate values(?,?,?)',(target,member,dump(dict(source='https://www.cnrtl.fr/etymologie/serviette',locator='TLFi, Étymologie 1 (1361, table), final derivation statement',chain=['servir','-iette','serviette'],scope='table linen only; archival -ette superseded for this development proposal only',canonical=False))))
    q('create table d411_candidate(projection text,model text,lexeme text,word text,F_min real,F_max real,A_min real,A_max real,Pe_min real,Pe_max real,possible integer,origin text,primary key(projection,model,lexeme))')
    q('create table d411_rank(projection text,model text,family text,language text,leader text,state text,certified integer check(certified=0),primary key(projection,model))')
    q('create table d411_competitor(projection text,model text,ordinal integer,kind text,reference text,cap real,formation text,slots text,primary key(projection,model,ordinal))')
    totals={}
    for table,n in [('stage643_model_rank',4008),('stage643_working_rank',4009)]:
        counts=Counter();edges=Counter()
        for model,p,b in q(f'select r.model,r.payload,b.payload from {table} r join stage643_current_recorded_pool b on b.model=r.model and b.rank_table=? order by r.model',(table,)):
            row=json.loads(p);pool=json.loads(b);f=row['family'];lang=row['language']
            values={x['lexeme']:x['F'] for x in row['documented_candidates']}
            words={x['lexeme']:x['word'] for x in row['documented_candidates']}
            assert sorted(row['possible_documented_representatives'])==possible(values)
            if model==target:
                assert not values
                lid,w,lo,hi=q('select id,word,F_lower,F_upper from ipm_lexeme where id=?',('et11:lexeme:10608',)).fetchone()
                values[lid]=[lo,hi];words[lid]=w
            ids=possible(values)
            floor=max(lo for lo,hi in values.values())
            for l,(lo,hi) in sorted(values.items()):
                # Conditional on an applicable derivative. No nominal Di, no automatic acceptance.
                q('insert into d411_candidate values(?,?,?,?,?,?,?,?,?,?,?,?)',(table,model,l,words[l],lo,hi,0,100,0,hi,int(l in ids),'review_only' if model==target else 'D407'))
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
                q('insert into d411_competitor values(?,?,?,?,?,?,?,?)',(table,model,i,kind,ref,cap,state,dump([s[:2] for s in scopes])))
                edges[state]+=1
            leader=ids[0] if len(ids)==1 else None
            if model!=target: assert leader==row['documented_representative']
            state='review_only' if model==target else 'overlap' if not leader else 'competition' if retained else 'coverage'
            q('insert into d411_rank values(?,?,?,?,?,?,0)',(table,model,f,lang,leader,state))
            counts[state]+=1
        assert counts==dict(overlap=1758,competition=803,coverage=n-2562,review_only=1)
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
            for t, in db.execute("select name from sqlite_master where type='table' and name glob 'd411_*' order by name"):
                for r in db.execute('select * from '+t+' order by rowid'):
                    dig.update(dump([t,r]).encode())
            print(dump(dict(history=stats,rank=result,logical_sha256=dig.hexdigest(),certified=False)))
            if dry: db.rollback()
        db.close()
        if not dry: os.replace(temp,dest)
    finally:
        temp.unlink(missing_ok=True)

if __name__=='__main__':
    assert possible({'a':[1,2],'b':[2,4]})==['a','b']
    assert possible({'a':[1,1],'b':[2,3]})==['b']
    build(*map(Path,sys.argv[1:4]),dry='--dry-run' in sys.argv)
