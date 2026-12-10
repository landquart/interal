#!/usr/bin/env python3
"""D332: replace the corrupted Leipzig transform in an explicitly experimental
source version, using the full contextual annotation already replayed from the
original locked corpus. This is an observed annotation-frequency source, not a
claim that every model annotation is a true lexical or sense classification.

The former verified source ledger and checkpoint remain available for rollback.
All German rank certificates depending on the former source are re-opened.
Unknown or conflicting lexical identity remains unknown. Unassigned annotation
tokens are retained as a separate count, not allocated to a particular lemma.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,math,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent;A=H.parent.parent
sys.path.insert(0,str(A/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash,documented,recalc
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('d332_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
PARENT='8cfd5de6d9a13ef42af92134f290ae15ef99a6bd81b6c6cb396f5488aa8dcea5'
PLEDGER='stage643_ipm_complete_native_eligible_d331'
LEDGER='stage643_ipm_contextual_leipzig_d332'
VERSIONS='stage643_source_revisions_d332'
HISTORY='stage643_rank_history_d332'
REV='d332-contextual-leipzig-annotation-source'
POOL='stage643_current_recorded_pool'
LEIP='de/deu_lemma_rank_word_ipm_corrected.json'
OLD='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
NEW='7113e72906e724258c9ecca566e91e23a3ff47276b401bd6b85ac80ac1995f02'
TYPED='c3a4b17833884ecc4d7fff632f37e74c173e5fb871379543636b27b4e04890ef'
RAW='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
N=6362754
UNASSIGNED=4231
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
Q=D.Decimal('.000001')
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def same(a,b):
    return isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)) and len(a)==len(b)==2 and all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def ipm(n,mode=D.ROUND_CEILING):return float((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
def norm(w):return unicodedata.normalize('NFC',w).lower()
def inventory(a):
    receipt=load(a.leipzig/'receipt.json');sm=receipt['source_metadata']
    need(sm['archive_sha256']==RAW and sm['old_approved_sha256']==OLD and sm['sentence_rows']==999926,'exact original corpus and historical source')
    need((receipt['annotation_denominator'],receipt['predicted_lemma_tokens'],receipt['unresolved_eligible_tokens'])==(N,N-UNASSIGNED,UNASSIGNED),'full annotation token census')
    need(receipt['model_annotations_not_gold'] and all(z['pass_'] for z in receipt['smoke']),'contextual annotation diagnostic')
    p=a.leipzig/'typed-lemma-counts.jsonl.gz';q=a.leipzig/'deu_lemma_rank_word_ipm_contextual_experimental.json'
    need(sha(p)==TYPED and sha(q)==NEW,'exact contextual source version')
    native=C.defaultdict(list);flat=C.Counter();rows=0
    with gzip.open(p,'rt',encoding='utf8') as f:
        for line in f:
            z=json.loads(line);w=z['lemma'];pos=z['upos'];n=z['count']
            need(type(n) is int and n>0 and isinstance(w,str) and w and isinstance(pos,str),'typed observation')
            rows+=1;flat[norm(w)]+=n
            native[up.key(w)].append(dict(head=w,upos=pos,count=n))
    need(rows==receipt['typed_lemma_keys'] and len(flat)==receipt['flat_lemma_keys'] and sum(flat.values())==N-UNASSIGNED,'all typed source observations')
    data=json.loads(q.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal)
    observed={}
    for _,r in data.items():
        (w,v),=r.items();need(w not in observed and w in flat,'source head label')
        need(v==(D.Decimal(flat[w])*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP),'independent full contextual IPM calculation')
        observed[w]=v
    need(set(observed)==set(flat),'complete contextual source list')
    meta=dict(source=LEIP,source_revision=REV,previous_source_sha256=OLD,corrected_source_sha256=NEW,
        original_source_sha256=RAW,typed_annotation_sha256=TYPED,denominator=N,
        assigned_tokens=N-UNASSIGNED,unassigned_tokens=UNASSIGNED,
        records=len(flat),typed_records=rows,bytes=q.stat().st_size,
        full_annotated_head_inventory=True,source_definition='count of contextual model lemma labels per eligible original token',
        source_unassigned_tokens_not_imputed=True,model_annotations_not_gold=True,sense_IPM_certified=False,
        diagnostic_overall=receipt['ud_diagnostic']['overall'],source_replacement_experimental_only=True,
        historical_source_preserved=True,production_changed=False)
    return native,meta
def reconcile(base,dst,affected,meta):
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        freq={i:(list(db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()),
                 list(db.execute('SELECT F_lower,F_upper FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone())) for i in affected}
        scope=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        db.execute(f'CREATE TABLE {HISTORY}(projection TEXT NOT NULL,model TEXT NOT NULL,rank_payload TEXT NOT NULL,pool_payload TEXT NOT NULL,PRIMARY KEY(projection,model)) WITHOUT ROWID')
        stats={};rechecks=[]
        for t in RANKS:
            cnt=C.Counter()
            for m,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM orig.{t} r JOIN orig.{POOL} p ON p.model=r.model AND p.rank_table=? ORDER BY r.model',(t,)):
                r=json.loads(p0);q=json.loads(q0)
                need(r.get('language')==q.get('language'),'rank language consistency')
                if r.get('language')!='de':
                    need(not any(x['lexeme'] in freq for x in r['documented_candidates']),'cross-language source leakage')
                    p,qv=p0,q0
                else:
                    db.execute(f'INSERT INTO {HISTORY} VALUES (?,?,?,?)',(t,m,p0,q0))
                    oldstrict=q['strict_recorded_representative']
                    for x in r['documented_candidates']:
                        i=x['lexeme'];need(i in freq and same(x['F'],freq[i][0]),'exact German prior candidate F')
                        x['F']=freq[i][1]
                        x['typed_frequency']=bool(json.loads(db.execute('SELECT payload FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()[0])['typed_frequency'])
                    for e in q['recorded_competitors']:
                        i=scope.get(e[1])
                        # Old source caps may understate the new annotation.
                        # The universal maximum F is safe until recalculated.
                        e[-1]=freq[i][1][1] if e[0]=='internal' and i in freq else 100.0
                    bounds,possible,winner=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
                    floor=bounds[0];holds=[e for e in q['recorded_competitors'] if e[-1]>=floor]
                    status='no_confirmed_candidate' if not possible else 'documented_intervals_overlap' if not winner else 'coverage_recheck_required'
                    r.update(documented_representative=winner,possible_documented_representatives=possible,frequency_bounds=bounds,
                             global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=True,
                             current_recorded_pool_status=status,captured_representative_with_previous_coverage=None)
                    r[STRICT]=None
                    q.update(documented_representative=winner,possible_documented_representatives=possible,representative_F_lower=floor if winner else None,
                             strict_recorded_representative=None,status=status,unbounded_or_overlapping_recorded_competitors=holds,
                             coverage_complete=False,global_certified=False)
                    if oldstrict:rechecks.append(dict(projection=t,model=m,prior_strict=oldstrict,reason='complete contextual source version replaces historical transform'))
                    p,qv=J(r),J(q);cnt['affected_models']+=1
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(p,m))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(qv,t,m))
                cnt[json.loads(qv)['status']]+=1
            cnt['scoped_winner_total']=db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
            stats[t]=dict(cnt)
        mirrors=0;legacy=[]
        for m,p in db.execute('SELECT id,payload FROM orig.model'):
            x=json.loads(p);changed=False
            for z in x.get('candidates',[]):
                i=z.get('lexeme')
                if i not in freq:continue
                if not same(z.get('F'),freq[i][0]):legacy.append([m,i]);continue
                z['F']=freq[i][1];changed=True
            if changed:db.execute('UPDATE model SET payload=? WHERE id=?',(J(x),m));mirrors+=1
        db.execute(f'CREATE TABLE {VERSIONS}(source_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES ipm_source(id)) WITHOUT ROWID')
        old=db.execute('SELECT * FROM orig.ipm_source WHERE id=?',(LEIP,)).fetchone()
        need(old[3]==OLD,'original source lock')
        p=json.loads(old[5]);lock=p['lock'];need(lock['sha256']==OLD,'previous metadata')
        db.execute(f'INSERT INTO {VERSIONS} VALUES (?,?)',(LEIP,J(dict(meta,previous_source_metadata=p))))
        p['frequency_revision']=REV;p['original_approved_sha256']=OLD
        p['source_repair_experimental']=True
        lock.update(sha256=NEW,bytes=meta['bytes'],records=meta['records'],
                    sourceVersion=REV,correctedSourcePath='leipzig-contextual-20261210/deu_lemma_rank_word_ipm_contextual_experimental.json',
                    normalizationDenominator=N,completeAnnotatedHeadInventory=True,
                    unassignedTokenCount=UNASSIGNED,modelAnnotationsNotGold=True)
        for k in ('cutoffIpm','minimumCount','minCount'):
            lock.pop(k,None)
        db.execute('UPDATE ipm_source SET sha256=?,payload=? WHERE id=?',(NEW,J(p),LEIP))
        db.commit()
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'post migration integrity')
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'model','ipm_source',VERSIONS,HISTORY}
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            if t not in tables:
                for x,y in [('main','orig'),('orig','main')]:
                    need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
        return stats,rechecks,mirrors,legacy,logical_hash(db,tables)
def run(a):
    parent=load(a.parent);manifest=load(a.manifest)
    need(parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base),'D331 parent lock')
    need(len(manifest)==22 and LEIP not in manifest,'historical manifest plus separately locked Leipzig source')
    a.out.mkdir(parents=True,exist_ok=False)
    native,meta=inventory(a)
    patch={};stats=C.Counter();observations=[]
    with ro(a.base) as c:
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,PLEDGER,'model'}
        need(logical_hash(c,tables)==PARENT,'current source and rank state')
        for i,s,l,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? ORDER BY lexeme_id',(LEIP,)):
            need(l=='de','source language')
            scope=up.proper_scope(c,i,l,w)
            if scope is None or json.loads(ev).get('conflicts'):
                new=[0.,None,None];state='contextual_source_scope_unresolved';rows=[];n=None
                stats['scope_held']+=1
            else:
                # The exact registered lexical label(s) define the source
                # lookup scope even for an unadmitted archival candidate.
                # This does not admit it to a family or certify a sense.
                keys={up.key(x) for x in scope['words']}
                need(keys and '' not in keys,'registered source head lookup')
                rows=[r for k in sorted(keys) for r in native.get(k,[])]
                n=sum(r['count'] for r in rows)
                exact={norm(x) for x in scope['words']}
                exact_count=sum(r['count'] for r in rows if norm(r['head']) in exact)
                # The denominator includes unresolved eligible tokens.
                # Preserve them as unallocated mass; the experimental upper
                # includes ALL such tokens, not a guessed distribution.
                # This is conditional on the contextual model annotation.
                cap=ipm(min(N,n+UNASSIGNED))
                new=[0.,cap,None];state=REV
                stats['scoped_source_rows']+=1;stats['positive_observed_head']+=bool(exact_count)
                stats['no_observed_head']+=not n;stats['prior_unknown_now_conditional_finite']+=hi is None
            proof=dict(kind='full_contextual_source_annotation_interval',source_revision=REV,source_model_annotations_not_gold=True,
                       prior_source_sha256=OLD,corrected_source_sha256=NEW,original_source_sha256=RAW,
                       source_scope=scope,observed_native_annotation_rows=rows,observed_broad_head_count=n,
                       observed_broad_head_IPM=ipm(n) if n is not None else None,
                       unresolved_source_annotation_tokens=UNASSIGNED,denominator=N,
                       experimental_conditional_on_contextual_annotation=True,actual_lexical_IPM_certified=False,
                       sense_IPM_certified=False,source_replacement_experimental_only=True)
            z=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=new,state=state,revision=REV,
                   approved_sha256=OLD,original_sha256=RAW,proof=proof)
            patch[i,s]=z
            observations.append(dict(lexeme=i,word=w,source=s,prior_IPM=[lo,hi],annotation_observation_IPM=proof['observed_broad_head_IPM'],
                                     experimental_interval=new[:2],annotation_version=REV,source_scope=scope,
                                     actual_lexical_IPM_certified=False))
            stats['old_point_moved_to_history']+=pt is not None
        need(len(patch)==2187 and stats['scoped_source_rows']+stats['scope_held']==2187,'all source slots')
    f=a.out/'bounds.jsonl.gz';gz_write(f,(patch[k] for k in sorted(patch)))
    gz_write(a.out/'source-observations.jsonl.gz',observations)
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),
               corrections=len(patch),sources={LEIP:dict(changed=len(patch))},source_version=meta,
               statistics=dict(stats),complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==audit['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and cfg[z['source']]['sha256']==OLD,'exact prior source lock')
    dst=a.out/'D332.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['corrected_pairs']==2187 and rr['legacy_F_recomputed_without_source_changes']==0,'source census')
    ranks,rechecks,mirrors,legacy,digest=reconcile(a.base,dst,{i for i,s in patch},meta)
    with ro(dst) as c:
        cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in c.execute('SELECT id,language,category,sha256 FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in c.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'source roster preserved')
        for i,l,lo,hi in c.execute('SELECT id,language,F_lower,F_upper FROM ipm_lexeme'):
            F,_=recalc({s:v for s,v in cfg.items() if v['language']==l},vals[i]);need(same(F,[lo,hi]),'independent full F replay')
        for t in RANKS:
            for m,p in c.execute(f'SELECT model,payload FROM {t}'):
                for z in json.loads(p)['documented_candidates']:
                    F=c.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(z['lexeme'],)).fetchone()
                    need(same(z['F'],F),'rank F consistency')
        need(logical_hash(c,{'stage643_v328_national_formation_scope_overlay'})=='1299156f6004787ed7badacb525080ee9c1029766d2bfe4e3ba1d94c96045f7e','formation preserved')
        unknown=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
    revised={s:dict(v) for s,v in manifest.items()}
    write(a.out/'leipzig-source-lock-d332.json',dict(source=LEIP,adapted_sha256=NEW,previous_adapted_sha256=OLD,sha256=RAW,
        corrected_source_path='leipzig-contextual-20261210/deu_lemma_rank_word_ipm_contextual_experimental.json',
        normalization_denominator=N,experimental=True,annotation_model_not_gold=True,unassigned_annotation_tokens=UNASSIGNED))
    write(a.out/'source-manifest-d332.json',revised);write(a.out/'source-version.json',meta)
    write(a.out/'rank-recheck.json',rechecks);write(a.out/'legacy-model-mirrors.json',legacy)
    out=dict(checkpoint='D332',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,source_pairs=56650,lexemes=14440,
             experimental_contextual_source_slots=len(patch),source_statistics=dict(stats),source_version=meta,
             previous_verified_source_unknown_upper=parent['unknown_after'],experimental_unknown_upper=unknown,
             source_points=points,rank_status=ranks,prior_rank_rechecks=len(rechecks),model_mirrors=mirrors,legacy_model_mirror_count=len(legacy),
             remaining=rem,canonical_parent_preserved=True,methodology_unchanged=True,source_roster_unchanged=True,
             production_changed=False,global_certified=False,complete=False,actual_lexical_IPM_recovery_complete=False,
             integrity_check='ok',foreign_key_check='ok')
    for n in ('parent.json','integration-receipt.json'):write(a.out/n,out)
    print('D332_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','leipzig','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
