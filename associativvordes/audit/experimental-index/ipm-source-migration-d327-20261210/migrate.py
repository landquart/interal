#!/usr/bin/env python3
"""Migrate exact source denominator repairs into a new experimental index.

Retain the prior canonical checkpoint and all source proofs. The source
numerator and lexical scope are unchanged by this numerical migration.
Rounded source points are migrated only if their old integer numerator
is unique. Interval endpoints are rounded outwards. No source added,
no F formula changed, no sense point inferred. Re-evaluate, rather than
blindly retain, prior ranking certificates affected by a lower F floor.
"""
import argparse,collections as C,decimal as D,gzip,json,math,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash,documented,recalc
LEDGER='stage643_ipm_denominator_migration_d327'
VERSIONS='stage643_source_revisions_d327'
REV='d327-verified-pre-cutoff-denominator-migration'
PARENT='a4d74883b15ab7b45ded24f6204a7d137cd94ccf62bcf8f5dc3ba00dd7c486fb'
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
POOL='stage643_current_recorded_pool'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
Q=D.Decimal('.000001');HALF=Q/2
SPECS={
'en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json':(1774340186,1793710860,133124,'wacky-denominators-20261210/en/full-eligible-denominator-corrected.json','16758afe9ae21a05dc22af24515c6429489927fc9931e136c9422f96e062e619'),
'de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json':(1146309487,1188614212,208732,'wacky-denominators-20261210/de/full-eligible-denominator-corrected.json','9e32550e4c092ff54b8a89dcd678a8bf5ebb5450856fda88c666871996f90e80'),
'ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json':(1464816263,1474385835,162487,'d326-unified-20261210/ruwac-repair/full-eligible-denominator-corrected.json','f9a73eab077e8b157cc963b24436147c7c1531b88efe0433323d6b89025e3276')
}
IT='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
IT_SPEC=(1559249022,1909826323,116014,'itwac-denominator-20261210/sorted.it.lemma.unigrams.denominator_corrected_experimental.json','08d43bfd30b135f6df2498bb595b1891b1e2f7352ad095a6ef293c420de023cb')
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def ipm(n,N):return (D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP)
def count_from_printed(v,N):
    x=D.Decimal(str(v))
    n=int((x*N/1000000).quantize(D.Decimal(1),rounding=D.ROUND_HALF_UP))
    if n<0 or ipm(n,N)!=x or (n>0 and ipm(n-1,N)==x) or ipm(n+1,N)==x:return None
    return n
def migrate_interval(lo,hi,pt,oldN,N):
    need(0<=lo and (hi is None or lo<=hi),'valid old interval')
    if pt is not None:
        need(lo==hi==pt,'old lexical point consistency')
        n=count_from_printed(pt,oldN)
        if n is not None:
            v=float(ipm(n,N))
            return [v,v,v],dict(route='unique_integer_numerator_from_previously_certified_rounded_lexical_point',count=n)
    ratio=D.Decimal(oldN)/N
    # The previous source bounds may be six-decimal rounded measurements.
    # Conservatively include their rounding cell before outward migration.
    L=0. if lo==0 else float(max(D.Decimal(0),(D.Decimal(str(lo))-HALF)*ratio).quantize(Q,rounding=D.ROUND_FLOOR))
    U=None if hi is None else 0. if hi==0 else min(hi,float(((D.Decimal(str(hi))+HALF)*ratio).quantize(Q,rounding=D.ROUND_CEILING)))
    need(U is None or L<=U,'migrated interval')
    need(L<=lo and (hi is None or U<=hi),'monotone denominator increase')
    return [L,U,None],dict(route='outward_scale_previous_source_interval',old_rounding_half_unit=str(HALF),former_point_retained_as_history=pt is not None)
def proof_denominators(e):
    def walk(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if 'denominator' in k and isinstance(v,int) and not isinstance(v,bool):yield v
                yield from walk(v)
        elif isinstance(x,list):
            for v in x:yield from walk(v)
    return sorted(set(walk(e)))
def audit_lists(a,manifest):
    versions={}
    for s,(oldN,N,nrows,path,h) in sorted({**SPECS,IT:IT_SPEC}.items()):
        p=a.approved/s;q=a.repaired/path
        need(sha(p)==manifest[s]['adapted_sha256'] and sha(q)==h,'exact source list hash')
        old=json.loads(p.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal)
        new=json.loads(q.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal)
        need(len(old)==len(new)==nrows and list(old)==list(new),'same source list row identity')
        mass=0
        for r in old:
            (w,v),=old[r].items();(w2,v2),=new[r].items()
            n=count_from_printed(v,oldN)
            need(w==w2 and n is not None and ipm(n,N)==v2,'same integer numerator, new denominator '+s)
            mass+=n
        need(mass==oldN,'historical cutoff mass')
        versions[s]=dict(source=s,old_denominator=oldN,new_denominator=N,old_sha256=manifest[s]['adapted_sha256'],
                         corrected_sha256=h,corrected_file=path,corrected_bytes=q.stat().st_size,records=nrows,
                         original_source_sha256=manifest[s]['sha256'],integer_numerators_reproduced=nrows,
                         normalization='official corpus denominator' if s==IT else 'full eligible lemma count mass before min100 display cutoff',
                         source_roster_unchanged=True,source_annotated_lemma_not_gold=True,sense_IPM_certified=False,
                         source_replacement_experimental_only=True)
    return versions
def same(a,b):
    return isinstance(a,(list,tuple)) and len(a)==2 and all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def reconcile_rank(base,dst,affected,versions):
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        freq={}
        for i in sorted(affected):
            a=db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()
            b=db.execute('SELECT F_lower,F_upper FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()
            need(a and b and all(x<=y+1e-10 for x,y in zip(b,a)),'F monotone source-scale correction')
            freq[i]=(list(a),list(b))
        scopes=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scopes or scopes[s]==i,'scope identity');scopes[s]=i
        stats={};invalidated=[]
        for t in RANKS:
            cnt=C.Counter()
            for m,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM orig.{t} r JOIN orig.{POOL} p ON p.model=r.model AND p.rank_table=? ORDER BY r.model',(t,)):
                r=json.loads(p0);q=json.loads(q0);changed=False
                for x in r['documented_candidates']:
                    i=x['lexeme']
                    if i in freq:
                        need(same(x['F'],freq[i][0]),'documented candidate prior F mismatch')
                        x['F']=freq[i][1]
                        changed|=not same(freq[i][0],freq[i][1])
                for e in q['recorded_competitors']:
                    i=scopes.get(e[1])
                    if e[0]=='internal' and i in freq:
                        cap=min(e[-1],freq[i][1][1])
                        changed|=cap!=e[-1];e[-1]=cap
                if changed:
                    bounds,poss,win=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
                    oldwin=r['documented_representative'];priorstrict=q['strict_recorded_representative'];floor=bounds[0]
                    # New F floors can invalidate frequency-dependent prior
                    # dispositions. External old caps remain conservative
                    # under a normalization that only decreases F.
                    holds=[e for e in q['recorded_competitors'] if e[-1]>=floor]
                    preserve=bool(priorstrict and win==priorstrict and not holds and q['status']==GOOD and not r[FLAG])
                    flag=bool(r[FLAG] or not preserve)
                    if not poss:status='no_confirmed_candidate'
                    elif not win:status='documented_intervals_overlap'
                    elif preserve:status=GOOD
                    else:status='coverage_recheck_required'
                    strict=win if preserve else None
                    if priorstrict and strict!=priorstrict:
                        invalidated.append(dict(projection=t,model=m,old_strict=priorstrict,old_floor=q['representative_F_lower'],
                                                new_winner=win,new_floor=floor,reason='source_normalization_changed'))
                    r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,
                             global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=flag,
                             current_recorded_pool_status=status)
                    r[STRICT]=strict
                    if not preserve:r['captured_representative_with_previous_coverage']=None
                    q.update(documented_representative=win,possible_documented_representatives=poss,representative_F_lower=floor if win else None,
                             strict_recorded_representative=strict,status=status,unbounded_or_overlapping_recorded_competitors=holds,
                             coverage_complete=False,global_certified=False)
                    p,qv=J(r),J(q);cnt['affected_models']+=1
                else:
                    p,qv=p0,q0
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(p,m))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(qv,t,m))
                cnt[json.loads(qv)['status']]+=1
            cnt['scoped_winner_total']=db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
            cnt['prior_scoped_winner_total']=db.execute(f'SELECT count(*) FROM orig.{POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
            stats[t]=dict(cnt)
        mirrors=0;legacy=[]
        for m,p in db.execute('SELECT id,payload FROM orig.model'):
            x=json.loads(p);changed=False
            for z in x.get('candidates',[]):
                i=z.get('lexeme')
                if i not in freq or same(freq[i][0],freq[i][1]):continue
                if not same(z.get('F'),freq[i][0]):
                    legacy.append([m,i]);continue
                z['F']=freq[i][1];changed=True
            if changed:db.execute('UPDATE model SET payload=? WHERE id=?',(J(x),m));mirrors+=1
        db.execute(f'CREATE TABLE {VERSIONS}(source_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES ipm_source(id)) WITHOUT ROWID')
        for s,z in sorted(versions.items()):
            old=db.execute('SELECT * FROM orig.ipm_source WHERE id=?',(s,)).fetchone()
            need(old[3]==z['old_sha256'],'prior source metadata')
            p=json.loads(old[5]);lock=p['lock']
            need(lock['sha256']==z['old_sha256'] and lock['records']==z['records'],'source lock prior')
            db.execute(f'INSERT INTO {VERSIONS} VALUES (?,?)',(s,J(dict(z,previous_source_metadata=p))))
            p['frequency_revision']=REV;p['original_approved_sha256']=z['old_sha256']
            p['source_repair_experimental']=True
            lock.update(sha256=z['corrected_sha256'],bytes=z['corrected_bytes'],records=z['records'],
                        sourceVersion=REV,correctedSourcePath=z['corrected_file'],normalizationDenominator=z['new_denominator'],
                        cutoffIpm=float(ipm(100,z['new_denominator'])))
            db.execute('UPDATE ipm_source SET sha256=?,payload=? WHERE id=?',(z['corrected_sha256'],J(p),s))
        db.commit()
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'post-migration integrity')
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'model','ipm_source',VERSIONS}
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            if t not in tables:
                for a0,b0 in (('main','orig'),('orig','main')):
                    need(db.execute(f'SELECT 1 FROM (SELECT * FROM {a0}."{t}" EXCEPT SELECT * FROM {b0}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
        return stats,mirrors,legacy,invalidated,logical_hash(db,tables)
def run(a):
    parent=load(a.parent);need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT and parent['unknown_after']==2089,'unified D326 lock')
    need(sha(a.manifest)==MANIFEST,'manifest lock')
    manifest=load(a.manifest);versions=audit_lists(a,manifest)
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};stats=C.defaultdict(C.Counter)
    with ro(a.base) as c:
        for i,s,l,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source ORDER BY lexeme_id,source_id'):
            if s not in versions:continue
            v=versions[s];e=json.loads(ev);denoms=proof_denominators(e)
            need(not e.get('conflicts'),'conflict in current source')
            need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(v['old_sha256'],),'old source lock')
            if s==IT:
                # The earlier native correction already used the official
                # denominator. Seven residual envelopes are upper-only and
                # may still be on the larger old scale; carry them safely.
                if v['new_denominator'] in denoms:
                    new=[lo,hi,pt];p=dict(route='previous_verified_itwac_official_denominator_retained')
                else:
                    need(lo==0 and pt is None and hi is not None,'uncertified Italian carryover must be upper-only')
                    new=[lo,hi,pt];p=dict(route='previous_conservative_upper_retained_no_lower_or_point',denominator_unresolved=True)
            else:
                allowed={v['old_denominator']}|({64241339} if l=='ru' else set())
                need(set(denoms)<=allowed,'unexpected previous source denominator '+s+str(denoms))
                new,p=migrate_interval(lo,hi,pt,v['old_denominator'],v['new_denominator'])
            stats[s][p['route']]+=1;stats[s]['changed_numeric_interval']+=new!=[lo,hi,pt]
            stats[s]['point_retained']+=new[2] is not None;stats[s]['unknown_upper']+=new[1] is None
            proof=dict(p,prior_source_version=v['old_sha256'],new_source_version=v['corrected_sha256'],
                       old_denominator=v['old_denominator'],new_denominator=v['new_denominator'],prior_denominator_mentions=denoms,
                       previous_lexical_scope_preserved=True,sense_IPM_certified=False)
            patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=new,
                            state=st if s==IT else REV,revision=REV,approved_sha256=v['old_sha256'],
                            original_sha256=v['original_source_sha256'],proof=proof)
    path=a.out/'bounds.jsonl.gz';gz_write(path,(patch[k] for k in sorted(patch)))
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=MANIFEST,correction_sha256=sha(path),corrections=len(patch),
               sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},
               versions=versions,numeric_stats={s:dict(v) for s,v in stats.items()},complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MANIFEST,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'exact row identity')
        need(cfg[z['source']]['sha256']==z['approved_sha256'],'prior source version')
    dst=a.out/'D327.sqlite'
    rr=apply(a.base,path,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==2089 and rr['corrected_pairs']==len(patch) and rr['legacy_F_recomputed_without_source_changes']==0,'source census')
    rankstats,mirrors,legacy,invalidated,digest=reconcile_rank(a.base,dst,{z['lexeme'] for z in patch.values()},versions)
    with ro(dst) as c:
        cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in c.execute('SELECT id,language,category,sha256 FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in c.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'same source roster')
        for i,l,lo,hi in c.execute('SELECT id,language,F_lower,F_upper FROM ipm_lexeme'):
            F,_=recalc({s:v for s,v in cfg.items() if v['language']==l},vals[i])
            need(same(F,[lo,hi]),'independent F replay')
        for t in RANKS:
            for m,p in c.execute(f'SELECT model,payload FROM {t}'):
                for z in json.loads(p)['documented_candidates']:
                    f=c.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(z['lexeme'],)).fetchone()
                    need(same(z['F'],f),'current rank candidate F mismatch')
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'final integrity')
        exact=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
    # The revised manifest deliberately carries the historical source identity
    # and new version; never silently point at the old on-disk list.
    revised={s:dict(v) for s,v in manifest.items()}
    for s,z in versions.items():
        revised[s].update(adapted_sha256=z['corrected_sha256'],previous_adapted_sha256=z['old_sha256'],
                          corrected_source_path=z['corrected_file'],normalization_denominator=z['new_denominator'],experimental=True)
    write(a.out/'source-manifest-d327.json',revised)
    write(a.out/'rank-recheck.json',invalidated)
    out=dict(checkpoint='D327',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,
             source_pairs=56650,lexemes=14440,source_versions_migrated=len(versions),source_records_migrated=len(patch),
             full_source_list_records_verified=sum(v['records'] for v in versions.values()),
             numeric_stats=audit['numeric_stats'],unknown_upper=2089,source_points=exact,rank_status=rankstats,
             model_mirrors=mirrors,legacy_mirrors=legacy,prior_strict_rank_rechecks=len(invalidated),
             methodology_unchanged=True,source_roster_unchanged=True,integrity_check='ok',foreign_key_check='ok',
             production_changed=False,global_certified=False,complete=False)
    for n in ('parent.json','integration-receipt.json'):write(a.out/n,out)
    print('D327_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','approved','repaired','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
