#!/usr/bin/env python3
"""Second-pass source identity recovery and versioned experimental index overlay.

All original subtitle count events were already replayed; reuse their verified
ledger instead of repeating morphological analysis. Add possible identity
readings supported by native source lemma annotations, existing lookup output,
and established canonical scopes. Such evidence is auxiliary, not independent
semantic confirmation. Keep incomplete-inventory and homonym uncertainty.
Compute alternative F intervals in a separate projection with the SAME source
roster and weights; never replace the approved current lexical IPM or ranks.
"""
import argparse,collections as C,decimal,gzip,hashlib,importlib.util,json,math,os,shutil,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210'))
from apply_bounds import J,need,sha,recalc,RANKS,logical_hash
U=AUDIT/'experimental-index/ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('canonical_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
D=decimal.Decimal;Q=D('.000001')
PARENT='37d6edc5c3fd574f84913a4fc9a789bb960920b564385368e4bcaefc7d8224eb'
OLD_LEDGER='stage643_ipm_full_native_and_parallel_merge_d320'
POOL='stage643_current_recorded_pool'
LEIP='de/deu_lemma_rank_word_ipm_corrected.json'
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
SRC='stage643_experimental_rebuilt_source_observation'
FREQ='stage643_experimental_rebuilt_source_F'
def load(p):return json.loads(p.read_bytes())
def norm(w):return unicodedata.normalize('NFC',w).lower()
def valid(w):return w.isalpha() and len(w)<=45
def iv(lo,hi,n):
    need(0<=lo<=hi<=n,'conditional count bounds')
    return [float((D(lo)*1000000/n).quantize(Q,rounding=decimal.ROUND_FLOOR)),
            float((D(hi)*1000000/n).quantize(Q,rounding=decimal.ROUND_CEILING))]
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def read_rows(p):
    with gzip.open(p,'rt',encoding='utf8') as f:
        for line in f:yield json.loads(line)
def native_heads(manifest,approved):
    # Other source lemma labels supply POSSIBLE self-readings only. No
    # transfer of frequency, no source duplication, no evidence of senses.
    native=C.defaultdict(set);locks={}
    for s,x in sorted(manifest.items()):
        if any(t in s for t in ('/hermit_','/bnc-','/es_wordlist')):continue
        p=approved/s;need(sha(p)==x['adapted_sha256'],'auxiliary native approved hash')
        count=0;z=json.loads(p.read_bytes())
        for _,r in z.items():
            (w,_),=r.items();w=norm(w)
            if valid(w):native[x['language']].add(w);count+=1
        locks[s]=dict(sha256=x['adapted_sha256'],eligible_head_records=count,role='possible annotated head identity only')
    return native,locks
def scope_index(c):
    scopes={};bylang=C.defaultdict(dict);canon=C.defaultdict(set)
    for i,l,w in c.execute('SELECT id,language,word FROM ipm_lexeme ORDER BY id'):
        z=up.proper_scope(c,i,l,w)
        if z and not z['editorial_label'] and (z['bound'] or z['scope_pins']):
            keys=sorted({norm(x) for x in z['words'] if valid(norm(x))})
            if len(keys) and all(valid(norm(x)) for x in z['words']):
                d=dict(lexeme=i,language=l,word=w,scope=z,keys=keys)
                scopes[i]=d;bylang[l][i]=set(keys);canon[l].update(keys)
    return scopes,bylang,canon
def subtitle_repair(root,source,identity,scopes,out):
    r=load(root/'receipt.json');need(r['source']==source,'source receipt identity')
    need(r['conditional_annotation_inventory_only'] and not r['candidate_inventory_exhaustiveness_certified'],'prior scope')
    path=root/'surface-readings.jsonl.gz';target=C.defaultdict(set)
    for i,keys in scopes.items():
        for k in keys:target[k].add(i)
    # First pass reuses original analyzer outputs as attested candidate
    # head labels, including lookup values that never needed a lookup.
    output_heads=set()
    for j,w,n,typed,lookup,state in read_rows(path):
        output_heads.update(norm(x[0]) for x in typed if valid(norm(x[0])))
        output_heads.update(norm(x) for x in lookup if valid(norm(x)))
    all_identity=set(identity)|output_heads
    den=r['experimental_eligible_denominator'];mass=0;eligible=0;nrows=0
    stat=C.Counter();groups=C.Counter();lo=C.Counter();hi=C.Counter()
    before_unknown=0;seen_unknown=0
    # Each source event enters exactly one candidate allocation group.
    for j,w,n,typed,lookup,state in read_rows(path):
        nrows+=1;need(j==nrows and type(n) is int and n>0,'surface locator and original count')
        mass+=n
        if state=='excluded_by_experimental_alpha_gate':
            stat['excluded']+=n;continue
        eligible+=n;k=norm(w.strip())
        v={norm(x[0]) for x in typed}|{norm(x) for x in lookup}
        if not v:before_unknown+=n
        if k in all_identity:
            if k not in v:stat['identity_candidate_added_mass']+=n
            v.add(k)
        if not v:
            seen_unknown+=n;continue
        v=tuple(sorted(v));groups[v]+=n
        stat['ambiguous_mass' if len(v)>1 else 'singleton_inventory_mass']+=n
        targets=set().union(*(target.get(w,set()) for w in v))
        for i in targets:
            hi[i]+=n
            if set(v)<=scopes[i]:lo[i]+=n
    need((nrows,mass,eligible)==(r['original_rows'],r['original_mass'],den),'original mass and row replay')
    need(before_unknown==r['unresolved_eligible_mass'] and seen_unknown<=before_unknown,'prior unresolved inventory lock')
    need(sum(groups.values())+seen_unknown==den and eligible+stat['excluded']==mass,'conservation')
    rootout=out/Path(source).stem;rootout.mkdir()
    gz_write(rootout/'refined-allocation-groups.jsonl.gz',([list(v),n] for v,n in sorted(groups.items())))
    all_lower=C.Counter();all_upper=C.Counter()
    for group,n in groups.items():
        for v in group:all_upper[v]+=n
        if len(group)==1:all_lower[group[0]]+=n
    gz_write(rootout/'refined-conditional-lemma-intervals.jsonl.gz',
        (dict(lemma=w,inventory_count_lower=all_lower[w],inventory_count_upper=all_upper[w],
            conditional_IPM=iv(all_lower[w],all_upper[w],den)) for w in sorted(all_upper)))
    # Aggregate once per event across a lexeme's alias set; never sum
    # overlapping marginal per-spelling upper bounds.
    result={}
    for i,keys in sorted(scopes.items()):
        head=iv(lo[i],hi[i],den)
        result[i]=dict(source=source,source_version='subtitle-candidate-inventory-v2',
            scope_keys=sorted(keys),candidate_count_interval=[lo[i],hi[i]],conditional_head_IPM=head,
            conditional_lexeme_IPM=[0.,head[1]] if hi[i]>0 else [0.,None],
            positive_candidate_inventory_evidence=bool(hi[i]),candidate_inventory_exhaustive=False,
            absent_candidate_inventory_is_not_zero=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,
            source_sha256=r['raw_sha256'],prior_approved_sha256=r['approved_sha256'],denominator=den,
            unresolved_inventory_mass=seen_unknown,homonym_mass_unallocated=True)
    summ=dict(source=source,original_rows=nrows,original_mass=mass,eligible_denominator=den,
        prior_unresolved_mass=before_unknown,refined_unresolved_mass=seen_unknown,identity_candidate_mass_added=stat['identity_candidate_added_mass'],
        ambiguity_mass=stat['ambiguous_mass'],singleton_inventory_mass=stat['singleton_inventory_mass'],
        candidate_heads=len(all_upper),groups=len(groups),positive_canonical_scopes=sum(v['positive_candidate_inventory_evidence'] for v in result.values()),
        canonical_scopes=len(result),complete_surface_replay=True,complete_lexical_certification=False,
        refined_groups_sha256=sha(rootout/'refined-allocation-groups.jsonl.gz'),
        refined_intervals_sha256=sha(rootout/'refined-conditional-lemma-intervals.jsonl.gz'))
    write(rootout/'receipt.json',summ);print('REFINED_SUBTITLE',J(summ),flush=True)
    return result,summ
def leipzig(a,scopes):
    r=load(a.leipzig/'receipt.json');need(r['source_metadata']['archive_sha256']=='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505' and r['source_metadata']['old_approved_sha256']=='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a','Leipzig source identity')
    need(r['annotation_denominator']==6362754 and r['predicted_lemma_tokens']==6358523 and r['unresolved_eligible_tokens']==4231 and r['model_annotations_not_gold'],'Leipzig verified receipt')
    typed=C.defaultdict(list);N=r['annotation_denominator'];total=0
    for z in read_rows(a.leipzig/'typed-lemma-counts.jsonl.gz'):
        typed[norm(z['lemma'])].append([z['lemma'],z['upos'],z['count']]);total+=z['count']
    need(total==r['predicted_lemma_tokens'],'contextual typed count mass')
    out={}
    for i,keys in sorted(scopes.items()):
        rs=[x for w in sorted(keys) for x in typed.get(w,[])]
        n=sum(x[2] for x in rs)
        hi=iv(0,n,N)[1]
        out[i]=dict(source=LEIP,source_version='leipzig-contextual-spacy-3.8.7-de-core-news-sm-3.8.0',
            source_sha256=r['source_metadata']['archive_sha256'],scope_keys=sorted(keys),annotated_lemma_POS_rows=rs,
            annotated_head_count=n,conditional_head_IPM=iv(n,n,N),conditional_lexeme_IPM=[0.,hi],
            annotation_absence_is_not_true_corpus_zero=True,positive_candidate_inventory_evidence=bool(n),
            actual_lexical_IPM_certified=False,sense_IPM_certified=False,denominator=N,
            unresolved_annotation_tokens=r['unresolved_eligible_tokens'],homonym_mass_unallocated=True)
    return out,dict(source=LEIP,original_sentence_count=r['source_metadata']['sentence_rows'],denominator=N,
        canonical_scopes=len(out),positive_annotated_scopes=sum(v['positive_candidate_inventory_evidence'] for v in out.values()),
        contextual_diagnostic=r['ud_diagnostic']['overall'],complete_lexical_certification=False)
def run(a):
    parent=load(a.parent);need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT and parent['unknown_after']==2089,'D320 verified parent')
    need(sha(a.manifest)==MANIFEST,'manifest lock')
    manifest=load(a.manifest)
    a.out.mkdir(parents=True,exist_ok=False)
    with ro(a.base) as c:
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,OLD_LEDGER,'model'}
        need(logical_hash(c,tables)==PARENT,'D320 source/rank state')
        scopes,bylang,canonical=scope_index(c)
        cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in c.execute('SELECT id,language,category,sha256 FROM ipm_source')}
        need(len(cfg)==23 and all(cfg[s]['sha256']==v['adapted_sha256'] for s,v in manifest.items()),'approved source roster')
        native,locks=native_heads(manifest,a.approved)
        observed={};summaries=[]
        subtitle=[s for s in manifest if '/hermit_' in s];need(len(subtitle)==9,'all subtitle sources')
        for s in sorted(subtitle):
            l=cfg[s]['language'];root=a.subtitles/l/Path(s).stem
            prior=load(root/'receipt.json')
            need(prior['raw_sha256']==manifest[s]['sha256'] and prior['approved_sha256']==cfg[s]['sha256'],'subtitle source version lock')
            z,r=subtitle_repair(root,s,native[l]|canonical[l],bylang[l],a.out)
            observed.update({(i,s):v for i,v in z.items()});summaries.append(r)
        z,r=leipzig(a,bylang['de']);observed.update({(i,LEIP):v for i,v in z.items()});summaries.append(r)
        basevalues=C.defaultdict(dict)
        for i,s,l,w,lo,hi in c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper FROM ipm_lexeme_source'):
            basevalues[i][s]=[lo,hi]
        bycat={l:{s:v for s,v in cfg.items() if v['language']==l} for l in bylang}
        profiles={i:(l,w,lo,hi) for i,l,w,lo,hi in c.execute('SELECT id,language,word,F_lower,F_upper FROM ipm_lexeme')}
        need(len(profiles)==14440 and sum(map(len,basevalues.values()))==56650,'complete canonical roster')
        source_rows=[];freq=[];stat=C.Counter()
        for i,(l,w,lo,hi) in sorted(profiles.items()):
            # If no source scope was established, retain canonical values
            # and explicitly record the alternate-source hold.
            vals={s:list(v) for s,v in basevalues[i].items()}
            used=[]
            for s in sorted(vals):
                if s not in subtitle and s!=LEIP:continue
                ob=observed.get((i,s))
                if not ob:
                    ob=dict(source=s,source_version='unresolved_canonical_identity',conditional_lexeme_IPM=None,
                            actual_lexical_IPM_certified=False,sense_IPM_certified=False)
                    stat['source_scope_held']+=1
                else:
                    vals[s]=ob['conditional_lexeme_IPM'];used.append(s)
                    stat['alternative_source_observations']+=1
                    if basevalues[i][s][1] is None:stat['canonical_unknown_with_experimental_observation']+=1
                ob=dict(ob,lexeme=i,word=w,language=l,canonical_IPM=basevalues[i][s],
                        canonical_source_replaced=False,alternative_only=True)
                source_rows.append((i,s,J(ob)))
            old,_=recalc(bycat[l],basevalues[i]);need(max(abs(old[0]-lo),abs(old[1]-hi))<=1e-10,'canonical F replay')
            F,cats=recalc(bycat[l],vals)
            stat['profiles_with_alternative_sources']+=bool(used)
            freq.append((i,J(dict(lexeme=i,word=w,language=l,canonical_F=[lo,hi],conditional_alternative_F=F,
                 categories=cats,alternative_sources=used,source_roster_unchanged=True,methodology_unchanged=True,
                 conditional_sensitivity_only=True,rank_certified=False,production_changed=False))))
    dst=a.out/'D320-rebuilt-source-overlay.sqlite';shutil.copyfile(a.base,dst)
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        db.execute(f'CREATE TABLE {SRC}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
        db.execute(f'CREATE TABLE {FREQ}(lexeme_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(lexeme_id) REFERENCES ipm_lexeme(id)) WITHOUT ROWID')
        db.executemany(f'INSERT INTO {SRC} VALUES (?,?,?)',source_rows)
        db.executemany(f'INSERT INTO {FREQ} VALUES (?,?)',freq);db.commit()
        db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            for a0,b0 in (('main','orig'),('orig','main')):
                need(db.execute(f'SELECT 1 FROM (SELECT * FROM {a0}."{t}" EXCEPT SELECT * FROM {b0}."{t}") LIMIT 1').fetchone() is None,'canonical table changed '+t)
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'overlay integrity')
        digest=logical_hash(db,{SRC,FREQ})
    gz_write(a.out/'canonical-source-overlay.jsonl.gz',(json.loads(z) for i,s,z in source_rows))
    gz_write(a.out/'conditional-F-overlay.jsonl.gz',(json.loads(z) for i,z in freq))
    summary=dict(parent_checkpoint='D320',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_overlay_sha256=digest,
        canonical_lexemes=len(profiles),canonical_source_pairs=56650,canonical_unknown_source_uppers=2089,
        source_observation_overlay_rows=len(source_rows),alternative_F_profiles=len(freq),statistics=dict(stat),
        sources=summaries,auxiliary_identity_source_locks=locks,approved_roster=23,canonical_rows_changed=0,
        all_existing_tables_byte_logically_equal=True,production_changed=False,global_certified=False,complete=False,
        scope='conditional alternative source reconstruction and F sensitivity, not new accepted lexical IPM')
    write(a.out/'receipt.json',summary)
    print('SOURCE_OVERLAY_SUMMARY',J({k:v for k,v in summary.items() if k not in ('sources','auxiliary_identity_source_locks')}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','approved','subtitles','leipzig','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
