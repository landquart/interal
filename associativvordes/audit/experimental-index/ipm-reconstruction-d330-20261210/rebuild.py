#!/usr/bin/env python3
"""Materialize the latest complete experimental source-observation projection.

The current canonical interval and the conditional annotation measurement are
separate typed fields. Reuse verified source-group counts, rejoin exact current
IDs, and recalculate all F profiles under the unchanged source roster/weights.
A conditional candidate inventory is not an exhaustive linguistic paradigm;
an absent possible reading is never treated as a certified lexical zero.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,math,sqlite3,sys,unicodedata,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;A=H.parent.parent
sys.path.insert(0,str(A/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,recalc,RANKS,logical_hash,documented
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('d330_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
PARENT='b8ecd12376400395d2b7e53a029ac12e165cfcf9897be2bab0bc3ad3b16cbc9b'
LEDGER='stage643_ipm_fr_denominator_envelope_d329'
VERSION='stage643_source_denominator_envelopes_d329'
OBS='stage643_d330_source_measurement'
FREQ='stage643_d330_recalculated_F'
RANK='stage643_d330_conditional_model_rank'
POOL='stage643_current_recorded_pool'
LEIP='de/deu_lemma_rank_word_ipm_corrected.json'
Q=D.Decimal('.000001')
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def read_rows(p):
    with gzip.open(p,'rt',encoding='utf8') as f:
        for line in f:yield json.loads(line)
def norm(w):return unicodedata.normalize('NFC',w).lower()
def ipm(n,N,mode):return float((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
def iv(lo,hi,N):return [ipm(lo,N,D.ROUND_FLOOR),ipm(hi,N,D.ROUND_CEILING)]
def same(a,b):return all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def targets(db):
    result=C.defaultdict(dict);holds=[]
    for i,l,w in db.execute('SELECT id,language,word FROM ipm_lexeme ORDER BY id'):
        z=up.proper_scope(db,i,l,w)
        if z:
            words={norm(x) for x in z['words']}
            if words and all(x.isalpha() for x in words):
                result[l][i]=dict(keys=words,scope=z,word=w);continue
        holds.append(dict(lexeme=i,language=l,word=w,reason='unresolved_canonical_lexical_identity'))
    return result,holds
def group_rejoin(a,s,scopes):
    root=a.old_overlay/Path(s).stem
    r=load(root/'receipt.json')
    need(r['source']==s,'prior exact source receipt')
    f=root/'refined-allocation-groups.jsonl.gz';pin=sha(f);need(pin==r['refined_groups_sha256'],'verified complete count group')
    N=r['eligible_denominator'];unresolved=r['refined_unresolved_mass'];count=0
    bykey=C.defaultdict(set)
    for i,z in scopes.items():
        for w in z['keys']:bykey[w].add(i)
    lo=C.Counter();hi=C.Counter();groups=0
    for v,n in read_rows(f):
        need(n>0 and v and len(set(v))==len(v),'nonempty unique allocation group')
        count+=n;groups+=1;v=set(v)
        hits=set().union(*(bykey.get(k,set()) for k in v))
        for i in hits:
            hi[i]+=n
            if v<=scopes[i]['keys']:lo[i]+=n
    need(count+unresolved==N and groups==r['groups'],'all source count events preserved')
    obs={}
    for i,z in sorted(scopes.items()):
        h=iv(lo[i],hi[i],N)
        obs[i]=dict(source=s,source_version='refined-candidate-inventory-v2',head_keys=sorted(z['keys']),
                    scope_identity=z['scope'],candidate_inventory_head_IPM=h,
                    conditional_lexeme_IPM=[0.,h[1]] if hi[i] else [0.,None],
                    positive_candidate_inventory_evidence=bool(hi[i]),candidate_counts=[lo[i],hi[i]],
                    candidate_inventory_exhaustive=False,annotation_absence_not_zero=True,
                    unresolved_surface_count_mass=unresolved,denominator=N,
                    source_group_sha256=pin,true_lexical_IPM_certified=False,sense_IPM_certified=False,
                    relation='measurement_of_enumerated_possible_lemma_readings_not_contextual_allocation')
    return obs,dict(source=s,scopes=len(obs),positive=sum(bool(hi[i]) for i in obs),groups=groups,
                    full_eligible_count=N,unresolved_inventory_count=unresolved,
                    source_group_sha256=pin,candidate_inventory_only=True)
def leipzig(a,scopes):
    r=load(a.leipzig/'receipt.json');sm=r['source_metadata']
    need(sm['archive_sha256']=='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505' and sm['sentence_rows']==999926,'same source corpus')
    N=r['annotation_denominator'];need((N,r['predicted_lemma_tokens'],r['unresolved_eligible_tokens'])==(6362754,6358523,4231),'full contextual token mass')
    counts=C.defaultdict(list);total=0
    f=a.leipzig/'typed-lemma-counts.jsonl.gz';pin=sha(f)
    for z in read_rows(f):
        n=z['count'];need(type(n) is int and n>0,'contextual count')
        counts[norm(z['lemma'])].append([z['lemma'],z['upos'],n]);total+=n
    need(total==r['predicted_lemma_tokens'],'annotation mass')
    # Preserve exact observed UPOS counts separately; do not use aggregate
    # diagnostic accuracy as a per-lemma error bound or sense allocation.
    obs={}
    for i,z in sorted(scopes.items()):
        rows=[x for w in sorted(z['keys']) for x in counts.get(w,[])]
        n=sum(x[2] for x in rows);head=iv(n,n,N)
        obs[i]=dict(source=LEIP,source_version='contextual-leipzig-spacy-3.8.7-de-core-news-sm-3.8.0',
                    scope_identity=z['scope'],head_keys=sorted(z['keys']),typed_annotation_counts=rows,
                    annotated_head_IPM=head,conditional_lexeme_IPM=[0.,head[1]] if n else [0.,None],
                    positive_candidate_inventory_evidence=bool(n),annotation_absence_not_lexical_zero=True,
                    denominator=N,unresolved_annotation_tokens=r['unresolved_eligible_tokens'],
                    source_group_sha256=pin,true_lexical_IPM_certified=False,sense_IPM_certified=False,
                    relation='same-corpus contextual model observation; not a gold lexeme or sense count')
    return obs,dict(source=LEIP,scopes=len(obs),positive=sum(x['positive_candidate_inventory_evidence'] for x in obs.values()),
                    full_eligible_count=N,unresolved_inventory_count=r['unresolved_eligible_tokens'],
                    source_group_sha256=pin,model_annotations_not_gold=True)
def reason(s,state,scope,obs):
    if '/hermit_' in s or s==LEIP:
        if not scope:return 'canonical_scope_not_resolved'
        if obs and obs.get('positive_candidate_inventory_evidence'):return 'positive_rebuilt_annotation_observation_only'
        return 'no_positive_rebuilt_annotation_in_recorded_scope'
    if 'rnc-orig' in s:return 'document_filtered_publisher_export_missing_full_lexical_inventory'
    if 'lexique383' in s or 'lexik.wikipedia' in s:return 'publisher_lexical_database_coverage_not_complete_corpus_inventory'
    if 'bnc-clean' in s or 'es_wordlist' in s:return 'aggregate_surface_counts_without_complete_context_or_lexical_preimage'
    if 'sorted.' in s or 'ruwac.' in s:return 'truncated_or_identity_unresolved_native_lemma_source'
    return 'source_coverage_or_canonical_identity_unresolved'
def run(a):
    parent=load(a.parent)
    need(parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base),'exact D329 parent')
    a.out.mkdir(parents=True,exist_ok=False)
    obs={};reports=[]
    with ro(a.base) as db:
        current={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'model',VERSION}
        need(logical_hash(db,current)==PARENT,'current source and rank lock')
        sc,holds=targets(db)
        cfg={s:dict(language=l,category=k,sha256=h,payload=json.loads(p)) for s,l,k,h,p in db.execute('SELECT id,language,category,sha256,payload FROM ipm_source')}
        need(len(cfg)==23,'approved source roster')
        for s in sorted(cfg):
            l=cfg[s]['language']
            if '/hermit_' in s:z,r=group_rejoin(a,s,sc[l])
            elif s==LEIP:z,r=leipzig(a,sc[l])
            else:continue
            obs.update({(i,s):x for i,x in z.items()});reports.append(r)
        need(len(reports)==10,'nine subtitle sources and one contextual corpus')
        values=C.defaultdict(dict);altvalues=C.defaultdict(dict);records=[];unresolved=[];stat=C.Counter();bylang=C.defaultdict(C.Counter)
        for i,s,l,w,lo,hi,pt,st,ev in db.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source ORDER BY lexeme_id,source_id'):
            old=[lo,hi];values[i][s]=old;z=obs.get((i,s));is_rebuilt='/hermit_' in s or s==LEIP
            # Explicit alternative calculation ONLY; conditional source
            # observations are never presented as accepted source bounds.
            if is_rebuilt and z:
                new=z['conditional_lexeme_IPM'];route='rebuilt_annotation_conditional'
            elif is_rebuilt:
                new=[0.,None];route='rebuilt_source_unresolved_scope'
            else:
                new=old;route='current_verified_or_held_source_interval'
            altvalues[i][s]=new
            stat[route]+=1;bylang[l][route]+=1
            r=dict(lexeme=i,source=s,language=l,word=w,canonical_IPM=old,canonical_lexical_point=pt,
                   canonical_state=st,conditional_alternative_IPM=new,alternative_route=route,
                   source_current_sha256=cfg[s]['sha256'],canonical_evidence_sha256=hashlib.sha256(ev.encode()).hexdigest(),
                   source_observation=z,source_replaced=False,sense_IPM_certified=False)
            records.append((i,s,J(r)))
            if hi is None:
                cause=reason(s,st,sc[l].get(i),z)
                unresolved.append(dict(lexeme=i,source=s,language=l,word=w,accepted_IPM=old,source_state=st,
                                       cause=cause,alternative_source_observation=z,source_identity=sc[l].get(i,{}).get('scope')))
                stat['accepted_unknown']+=1;stat['accepted_unknown_with_positive_rebuilt_observation']+=bool(z and z['positive_candidate_inventory_evidence'])
                bylang[l]['accepted_unknown']+=1;bylang[l]['accepted_unknown_with_positive_rebuilt_observation']+=bool(z and z['positive_candidate_inventory_evidence'])
            stat['conditional_unknown']+=new[1] is None
            bylang[l]['conditional_unknown']+=new[1] is None
        need(len(records)==56650 and len(values)==14440 and len(unresolved)==parent['unknown_upper'],'complete canonical roster')
        frequencies={};frows=[]
        for i,l,w,lo,hi in db.execute('SELECT id,language,word,F_lower,F_upper FROM ipm_lexeme ORDER BY id'):
            cfg0={s:x for s,x in cfg.items() if x['language']==l}
            old,_=recalc(cfg0,values[i]);need(same(old,[lo,hi]),'canonical F replay')
            F,cats=recalc(cfg0,altvalues[i]);frequencies[i]=F
            frows.append((i,J(dict(lexeme=i,language=l,word=w,canonical_F=[lo,hi],conditional_alternative_F=F,
                                   conditional_categories=cats,source_roster_unchanged=True,methodology_unchanged=True,
                                   sensitivity_only=True,rank_certified=False,production_changed=False))))
        rr=[];rank_stats=C.defaultdict(C.Counter)
        for tab in RANKS:
            for m,p in db.execute(f'SELECT model,payload FROM {tab} ORDER BY model'):
                r=json.loads(p)
                cs={x['lexeme']:frequencies[x['lexeme']] for x in r['documented_candidates']}
                bounds,possible,winner=documented(cs)
                # Rebuilt source allocations are conditional. Never promote
                # a winner or external candidate disposition on this lane.
                rank_stats[tab]['models']+=1
                rank_stats[tab]['conditional_documented_unique']+=winner is not None
                rank_stats[tab]['conditional_documented_overlap']+=len(possible)>1
                rr.append((tab,m,J(dict(projection=tab,model=m,conditional_documented_candidates=cs,
                                        conditional_F_bounds=bounds,conditional_possible_documented_representatives=possible,
                                        conditional_documented_representative=winner,global_certified=False,strict_recorded_representative=None,
                                        external_candidate_coverage_recheck_required=True,
                                        canonical_representative_retained_in_prior_projection=r['documented_representative']))))
    dst=a.out/'D330.sqlite';shutil.copyfile(a.base,dst)
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        db.execute(f'CREATE TABLE {OBS}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
        db.execute(f'CREATE TABLE {FREQ}(lexeme_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(lexeme_id) REFERENCES ipm_lexeme(id)) WITHOUT ROWID')
        db.execute(f'CREATE TABLE {RANK}(projection TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(projection,model)) WITHOUT ROWID')
        db.executemany(f'INSERT INTO {OBS} VALUES (?,?,?)',records)
        db.executemany(f'INSERT INTO {FREQ} VALUES (?,?)',frows)
        db.executemany(f'INSERT INTO {RANK} VALUES (?,?,?)',rr)
        db.execute(f'''CREATE VIEW stage643_d330_current_candidates AS
        SELECT b.membership_id,b.model_id,b.F_lower,b.F_upper,b.typed_frequency,
               COALESCE(m.lexeme_id,s.lexeme_id) AS lexeme_id,
               f.payload AS conditional_frequency_projection
        FROM binding b LEFT JOIN membership m ON m.id=b.membership_id
        LEFT JOIN (SELECT id,MIN(lexeme_id) AS lexeme_id FROM ipm_scope GROUP BY id) s ON s.id=b.membership_id
        JOIN {FREQ} f ON f.lexeme_id=COALESCE(m.lexeme_id,s.lexeme_id)''')
        need(db.execute('SELECT count(*) FROM stage643_d330_current_candidates').fetchone()==db.execute('SELECT count(*) FROM binding').fetchone(),'complete live candidate export')
        db.commit()
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            for x,y in [('main','orig'),('orig','main')]:
                need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'canonical data drift '+t)
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database integrity')
        digest=logical_hash(db,{OBS,FREQ,RANK})
        candidates=db.execute('SELECT count(*) FROM stage643_d330_current_candidates').fetchone()[0]
    gz_write(a.out/'source-measurements.jsonl.gz',(json.loads(z) for i,s,z in records))
    gz_write(a.out/'conditional-F.jsonl.gz',(json.loads(z) for i,z in frows))
    gz_write(a.out/'conditional-rank.jsonl.gz',(json.loads(z) for t,m,z in rr))
    gz_write(a.out/'unresolved-source-scopes.jsonl.gz',unresolved)
    cause=C.Counter(z['cause'] for z in unresolved)
    out=dict(checkpoint='D330',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,
             source_pairs=len(records),lexemes=len(frows),conditional_model_rank_rows=len(rr),live_candidate_export_rows=candidates,
             source_roster=23,rebuilt_sources=reports,statistics=dict(stat),languages={l:dict(v) for l,v in sorted(bylang.items())},
             unresolved_causes=dict(cause),unresolved_accepted_source_rows=len(unresolved),unresolved_scope_identities=len(holds),
             conditional_rank_statistics={t:dict(v) for t,v in rank_stats.items()},all_canonical_tables_preserved=True,
             source_observation_projection_complete=True,accepted_IPM_recovery_complete=False,production_changed=False,
             global_certified=False,complete=False,methodology_unchanged=True,integrity_check='ok',foreign_key_check='ok')
    for n in ('parent.json','integration-receipt.json'):write(a.out/n,out)
    print('D330_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','old-overlay','leipzig','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
