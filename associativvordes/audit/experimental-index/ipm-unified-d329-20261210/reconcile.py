#!/usr/bin/env python3
"""D329: merge append-only formation proofs and repair French denominator bounds.

The exact French historical numerators are proven by a whole-export replay.
For a fixed normalized head and historical >=100 cutoff, an omitted head
can contribute at most 99 retained occurrences to the pre-cutoff denominator.
This bounds the denominator without inventing the unknown rare-word gate.
A documented raw-export normalization is preserved as a distinct scenario.
No source weights, family memberships, model identities or production changes.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,math,re,shutil,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash,documented,recalc
W=H.parent/'ipm-source-repair/wacky-denominators-20261210/rebuild.py'
sp=importlib.util.spec_from_file_location('wacky_native',W);wac=importlib.util.module_from_spec(sp);sp.loader.exec_module(wac)
SRC='fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
OLDN=1290197149
RAWN=1613814648
RAW='cf58927cf463ba2f8b67a0f2cf21996c0920e1ef9372e8cf592d3ae096aa1b48'
APP='09de70450141e70237837a9bf4df91b18b4e3e22322c61e96bcdab31e5064f2c'
RAW_BODY='479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4'
P327='59f690daf7342b22c5892d869128d2b900b63d6ed440e02995453e9963357a32'
P328='1299156f6004787ed7badacb525080ee9c1029766d2bfe4e3ba1d94c96045f7e'
L327='stage643_ipm_denominator_migration_d327'
V327='stage643_source_revisions_d327'
LEDGER='stage643_ipm_fr_denominator_envelope_d329'
VERSION='stage643_source_denominator_envelopes_d329'
REV='d329-fr-verified-numerator-uncertain-eligible-denominator'
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
Q=D.Decimal('.000001');HALF=Q/2
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def same(a,b):
    return isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)) and len(a)==len(b)==2 and all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def ipm(n,N,mode=D.ROUND_HALF_UP):return (D.Decimal(n)*1000000/N).quantize(Q,rounding=mode)
def recover_count(v,N):
    x=D.Decimal(str(v));n=int((x*N/1000000).quantize(D.Decimal(1),rounding=D.ROUND_HALF_UP))
    if n<0 or ipm(n,N)!=x or (n>0 and ipm(n-1,N)==x) or ipm(n+1,N)==x:return None
    return n
def replay_fr(a):
    need(sha(a.raw)==RAW and sha(a.approved)==APP,'native French locks')
    old=json.loads(a.approved.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal)
    approved={};ranks={}
    for rank,o in old.items():
        (w,v),=o.items();n=recover_count(v,OLDN)
        need(w not in approved and n is not None and n>=100,'unique approved integer numerator')
        approved[w]=n;ranks[w]=rank
    need(len(approved)==119708 and sum(approved.values())==OLDN,'approved roster/mass')
    counts=C.Counter();rows=mass=excluded=0;h=hashlib.sha256();tail=b''
    for ch in wac.member_bytes(a.raw):
        h.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
        for line in lines:
            p,b=line.rstrip(b'\r').split(b'\t',1);n=int(p);need(n>0,'native positive count')
            rows+=1;mass+=n;x=wac.normal(b.decode('latin1'))
            if n==1 and x.count('-')>=3:excluded+=n;continue
            counts[x]+=n
    need(not tail.strip() and (rows,mass,h.hexdigest())==(5182078,RAWN,RAW_BODY),'exact source census')
    need(all(counts[w]==n for w,n in approved.items()),'all historical numerators verified')
    # No assumption of the precise low-frequency eligibility gate. The
    # cutoff applies to each normalized aggregate, as in the proven
    # other WaCky cleaners. The upper bound is conditional on this
    # exact historical normalizer and per-head minimum-count convention.
    rare_upper=sum(min(99,n) for w,n in counts.items() if w not in approved)
    upper=OLDN+rare_upper
    need(OLDN<=upper<=RAWN-excluded,'denominator interval')
    # Additional deterministic gate reproductions are diagnostics only.
    # A perfect min100 roster cannot identify arbitrary below-cutoff choices.
    alphabet='a-zàâäæçéèêëîïôöœùûüÿ'
    pat=re.compile(fr'[{alphabet}]+(?:[-\'][{alphabet}]+)*\Z')
    gates=[]
    for maxlen in (36,42,45):
        for one in ('all','french_core','none'):
            kept={w:n for w,n in counts.items() if pat.fullmatch(w) and len(w)<=maxlen and w.count('-')<=3 and w.count("'")<=2 and (len(w)>1 or one=='all' or (one=='french_core' and w in {'a','à','y','ô'}))}
            roster={w:n for w,n in kept.items() if n>=100}
            gates.append(dict(max_length=maxlen,one_letter_policy=one,eligible_mass=sum(kept.values()),eligible_keys=len(kept),
                             missing_approved=len(set(approved)-set(roster)),extra_min100=len(set(roster)-set(approved)),numerator_mismatches=sum(approved[w]!=roster[w] for w in set(approved)&set(roster)),
                             exact_cutoff_roster=roster==approved))
    gz_write(a.out/'fr-verified-head-intervals.jsonl.gz',
        (dict(rank=ranks[w],head=w,count=n,eligible_denominator_IPM=[str(ipm(n,upper,D.ROUND_FLOOR)),str(ipm(n,OLDN,D.ROUND_CEILING))],
              raw_export_IPM=str(ipm(n,RAWN)),sense_IPM_certified=False) for w,n in sorted(approved.items(),key=lambda x:int(ranks[x[0]]))))
    r=dict(source=SRC,raw_sha256=RAW,approved_sha256=APP,body_sha256=RAW_BODY,native_rows=rows,raw_export_mass=mass,
           singleton_multihyphen_excluded=excluded,approved_rows=len(approved),all_numerators_reproduced=True,approved_numerator_mass=OLDN,
           conditional_eligible_denominator_interval=[OLDN,upper],unthresholded_eligible_denominator_exact=False,
           omitted_normalized_buckets=len(counts)-len(approved),omitted_bucket_mass_upper=rare_upper,
           proof_scope='historical shared normalizer and per-normalized-head min100 convention; no arbitrary rare-word admission rule',
           raw_export_denominator=RAWN,raw_export_scenario_not_official_corpus_total=True,
           gate_diagnostics=gates,interval_file_sha256=sha(a.out/'fr-verified-head-intervals.jsonl.gz'),
           sense_IPM_certified=False,production_changed=False)
    write(a.out/'fr-receipt.json',r);print('FR_DENOMINATOR',J(r),flush=True)
    return r
def merge(a):
    p,q=load(a.parent),load(a.formation_parent)
    need(p['logical_sha256']==P327 and p['physical_sha256']==sha(a.base),'D327 parent lock')
    need(q['logical_sha256']==P328 and q['physical_sha256']==sha(a.formation),'D328 parent lock')
    dst=a.out/'merged.sqlite';shutil.copyfile(a.base,dst)
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,L327,'model','ipm_source',V327}
        need(logical_hash(db,tables)==P327,'D327 exact frequency/rank state')
        with ro(a.formation) as fc:need(logical_hash(fc,{'stage643_v328_national_formation_scope_overlay'})==P328,'D328 exact new formation scope')
        db.execute('attach database ? as formation',(a.formation.resolve().as_uri()+'?mode=ro&immutable=1',))
        main=dict(db.execute("SELECT name,sql FROM main.sqlite_master WHERE type IN ('table','view')"))
        add=[];verified=0
        for t,typ,sql in db.execute("SELECT name,type,sql FROM formation.sqlite_master WHERE type IN ('table','view') ORDER BY rowid").fetchall():
            if not (re.fullmatch(r'stage643_v\d+_national_formation_scope_overlay',t) or re.fullmatch(r'stage643_v\d+_effective_scope_formation',t)):continue
            if t in main:
                need(sql==main[t],'formation schema mismatch '+t)
                if typ=='table':
                    for x,y in [('main','formation'),('formation','main')]:
                        need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'conflicting shared formation '+t)
                verified+=1;continue
            db.execute(sql)
            if typ=='table':db.execute(f'INSERT INTO main."{t}" SELECT * FROM formation."{t}"')
            add.append([t,typ])
        need(any(t=='stage643_v328_national_formation_scope_overlay' for t,_ in add),'latest scope copied')
        need(logical_hash(db,tables)==P327,'frequency and rank state preserved')
        # Shared view result is exact for all formation-scope fields.
        t='stage643_v328_effective_scope_formation'
        for x,y in [('main','formation'),('formation','main')]:
            need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'latest formation view drift')
        db.commit()
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'merged integrity')
    return dst,dict(appended=add,verified_shared_formation_objects=verified,latest_formation_logical_sha256=P328,previous_frequency_logical_sha256=P327)
def fr_patch(base,a,manifest,receipt):
    N=receipt['conditional_eligible_denominator_interval'][1]
    ratio=D.Decimal(OLDN)/N
    p={};stats=C.Counter()
    with ro(base) as db:
        for i,s,l,w,lo,hi,pt,st,ev in db.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? ORDER BY lexeme_id',(SRC,)):
            need(l=='fr' and not json.loads(ev).get('conflicts'),'prior identity')
            if lo==0 and pt is None:stats['unchanged_upper_only']+=1;continue
            n=recover_count(pt,OLDN) if pt is not None else None
            if n is not None:
                low=float(ipm(n,N,D.ROUND_FLOOR));high=float(ipm(n,OLDN,D.ROUND_CEILING));point=None
                # Preserve published rounding semantics if endpoints coincide.
                if low==high:point=low
            else:
                low=0. if lo==0 else float(max(D.Decimal(0),(D.Decimal(str(lo))-HALF)*ratio).quantize(Q,rounding=D.ROUND_FLOOR))
                high=hi;point=None
            need(0<=low and (high is None or high>=low),'corrected interval')
            if [low,high,point]==[lo,hi,pt]:stats['unchanged']+=1;continue
            proof=dict(kind='denominator_range_not_point',source_native_proof='all source-native printed numerators replayed',
                       denominator_lower=OLDN,denominator_upper=N,conditional_historical_gate_uncertainty=True,
                       exact_prior_integer_numerator=n,prior_lexical_scope_preserved=True,source_receipt_sha256=sha(a.out/'fr-receipt.json'),
                       sense_IPM_certified=False)
            p[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=[low,high,point],state=REV,revision=REV,
                        approved_sha256=APP,original_sha256=RAW,proof=proof)
            stats['intervals_updated']+=1;stats['old_points_downgraded']+=pt is not None and point is None
    need(p,'French source patches')
    return p,dict(stats)
def reconcile_rank(base,dst,affected,receipt):
    changed=[];rechecks=[];stat={}
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        fs={i:(list(db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()),
               list(db.execute('SELECT F_lower,F_upper FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone())) for i in affected}
        scope=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        for t in RANKS:
            cnt=C.Counter()
            for m,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM orig.{t} r JOIN orig.{POOL} p ON p.model=r.model AND p.rank_table=? ORDER BY r.model',(t,)):
                r=json.loads(p0);q=json.loads(q0);dirty=False
                for x in r['documented_candidates']:
                    i=x['lexeme']
                    if i in fs:
                        need(same(x['F'],fs[i][0]),'prior candidate frequency')
                        x['F']=fs[i][1]
                        x['typed_frequency']=bool(json.loads(db.execute('SELECT payload FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()[0])['typed_frequency'])
                        dirty=True
                for e in q['recorded_competitors']:
                    i=scope.get(e[1])
                    if e[0]=='internal' and i in fs:
                        e[-1]=max(e[-1],fs[i][1][1]);dirty=True
                if dirty:
                    bounds,poss,win=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
                    floor=bounds[0];prior=q['strict_recorded_representative']
                    holds=[e for e in q['recorded_competitors'] if e[-1]>=floor]
                    # If the floor decreased, a previously disposed opponent
                    # may become relevant even when not in the live cap list.
                    preserve=bool(prior and win==prior and not holds and q['status']==GOOD and not r[FLAG] and q['representative_F_lower'] is not None and floor>=q['representative_F_lower']-1e-10)
                    flag=bool(r[FLAG] or not preserve)
                    status='no_confirmed_candidate' if not poss else 'documented_intervals_overlap' if not win else GOOD if preserve else 'coverage_recheck_required'
                    strict=win if preserve else None
                    if prior and strict!=prior:rechecks.append(dict(projection=t,model=m,previous_strict=prior,previous_floor=q['representative_F_lower'],new_floor=floor,reason='French denominator uncertainty; previous competitor exclusions must be rechecked'))
                    r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=flag,current_recorded_pool_status=status)
                    r[STRICT]=strict
                    if not preserve:r['captured_representative_with_previous_coverage']=None
                    q.update(documented_representative=win,possible_documented_representatives=poss,representative_F_lower=floor if win else None,strict_recorded_representative=strict,status=status,unbounded_or_overlapping_recorded_competitors=holds,coverage_complete=False,global_certified=False)
                    p,qv=J(r),J(q);cnt['affected_models']+=1
                else:p,qv=p0,q0
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(p,m));db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(qv,t,m))
                cnt[json.loads(qv)['status']]+=1
            stat[t]=dict(cnt)
        # The old model.payload snapshots are historical: only update a
        # mirror if it still exactly refers to the previous current F.
        mirrors=0;legacy=[]
        for m,p in db.execute('SELECT id,payload FROM orig.model'):
            x=json.loads(p);dirty=False
            for z in x.get('candidates',[]):
                i=z.get('lexeme')
                if i not in fs:continue
                if not same(z.get('F'),fs[i][0]):legacy.append([m,i]);continue
                z['F']=fs[i][1];dirty=True
            if dirty:db.execute('UPDATE model SET payload=? WHERE id=?',(J(x),m));mirrors+=1
        db.execute(f'CREATE TABLE {VERSION}(source_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES ipm_source(id)) WITHOUT ROWID')
        db.execute(f'INSERT INTO {VERSION} VALUES (?,?)',(SRC,J(receipt)))
        # Retain exact old source-file hash: current list-format loader does
        # not accept interval records. Publish a separate versioned ledger.
        db.commit()
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'final integrity')
        mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'model',VERSION}
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            if t not in mutable:
                for x,y in [('main','orig'),('orig','main')]:
                    need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
        return stat,rechecks,mirrors,legacy,logical_hash(db,mutable)
def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    manifest=load(a.manifest);need(len(manifest)==22 and manifest[SRC]['adapted_sha256']==APP,'manifest French identity')
    base,merge_report=merge(a)
    receipt=replay_fr(a)
    patch,stats=fr_patch(base,a,manifest,receipt)
    path=a.out/'bounds.jsonl.gz';gz_write(path,(patch[k] for k in sorted(patch)))
    audit=dict(base_sha256=sha(base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(path),corrections=len(patch),sources={SRC:dict(changed=len(patch))},merge=merge_report,fr=receipt,stats=stats,complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==audit['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and cfg[z['source']]['sha256']==APP,'source row lock')
    dst=a.out/'D329.sqlite'
    rr=apply(base,path,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==2089 and rr['corrected_pairs']==len(patch) and rr['legacy_F_recomputed_without_source_changes']==0,'source census')
    rank,rechecks,mirrors,legacy,digest=reconcile_rank(base,dst,{i for i,s in patch},receipt)
    with ro(dst) as db:
        cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in db.execute('SELECT id,language,category,sha256 FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in db.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'source roster')
        for i,l,lo,hi in db.execute('SELECT id,language,F_lower,F_upper FROM ipm_lexeme'):
            F,_=recalc({s:v for s,v in cfg.items() if v['language']==l},vals[i]);need(same(F,[lo,hi]),'full independent F replay')
        # Current rank candidate F matches current lexical F.
        for t in RANKS:
            for m,p in db.execute(f'SELECT model,payload FROM {t}'):
                for z in json.loads(p)['documented_candidates']:
                    f=db.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(z['lexeme'],)).fetchone();need(same(z['F'],f),'rank F')
        need(logical_hash(db,{'stage643_v328_national_formation_scope_overlay'})==P328,'latest formation preserved')
        points=db.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        unknown=db.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        need(unknown==2089,'unknown census')
        remaining=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
    out=dict(checkpoint='D329',parent_frequency_sha256=P327,parent_formation_sha256=P328,physical_sha256=sha(dst),logical_sha256=digest,merge=merge_report,
             fr=receipt,fr_index_rows_updated=len(patch),source_stats=stats,source_pairs=56650,lexemes=14440,source_points=points,unknown_upper=unknown,
             remaining=remaining,rank_status=rank,prior_rank_rechecks=len(rechecks),legacy_model_mirror_count=len(legacy),model_mirrors=mirrors,
             methodology_unchanged=True,source_roster_unchanged=True,integrity_check='ok',foreign_key_check='ok',production_changed=False,global_certified=False,complete=False)
    write(a.out/'rank-recheck.json',rechecks);write(a.out/'legacy-model-mirrors.json',legacy)
    for n in ('parent.json','integration-receipt.json'):write(a.out/n,out)
    base.unlink()
    print('D329_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','formation','formation-parent','raw','approved','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
