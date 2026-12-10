#!/usr/bin/env python3
"""D334: all nine subtitle source versions, represented as allocation groups.

The underlying aggregate counts are exact. A candidate inventory is not an
exhaustive linguistic analysis. Consequently neither these intervals nor the
resulting F values certify the true lexical/sense frequency. The D331-D333
accepted source-evidence checkpoint remains unchanged. This separate experiment
does not allocate ambiguous words to the first parse, and includes every
unassigned eligible token in the conditional upper envelope. For a registered
alias set an event is counted at most once.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,math,shutil,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent;A=H.parent.parent
sys.path.insert(0,str(A/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
sys.path.insert(0,str(H.parent/'ipm-profile-consistency-d333-20261210'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash,documented,recalc
from repair import metadata,refresh,equivalent
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('d334_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
PARENT='63f31a592fcb461bd6a69fe5d3d3649916ec7c51085ca80d86e2c1324c26895d'
PLEDGER='stage643_ipm_profile_metadata_correction_d333'
LEDGER='stage643_ipm_subtitle_allocation_migration_d334'
VERSIONS='stage643_source_revisions_d334'
HISTORY='stage643_rank_history_d334'
REV='d334-conditional-subtitle-allocation-inventory'
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
Q=D.Decimal('.000001')
PINS={
'de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(192746,155349177,2939850,'40b5e5bb156acb930f993ef862f45cda2f5102025f30ae59ad95de99f6c6cabd'),
'en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(156620,534751689,4658049,'b4bc17017eef3bb5ea980fadcd1a51c05ea21aded94b190c33e13c56612ef165'),
'en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(165328,690871578,5729326,'33be14c25a54d1f488eae7cb4c9511cac2b756b4cd17077f7a22c914895f3357'),
'es/hermit_2016_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(72380,356348667,14909171,'c75f66beddb023b9972045db563ecdaff043de29ad5d1a262cd2dc160a59722e'),
'es/hermit_2018_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(74765,421804324,17411501,'af60bf52c5c18947c38a670a4ad4294e31c8ecec2f1e46051120df2b91a98a3c'),
'fr/hermit_2018_fr_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(106867,290030143,3120266,'4a3fefd17b33d9b2474ce784e6fe77f99bb453f32f45ae7914d007b6146fcab4'),
'it/hermit_2016_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(80582,186145416,6562360,'658b599052878e2f2be0b1b8d5418dfb2abc3690d218ba153d59c3ad95ea7a3b'),
'it/hermit_2018_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':(83254,241444117,8334827,'f80bbeab568e5f6ac5efa5f584ec624fd18c03f7a56e7115f87b9384f3ecc615'),
'ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json':(130874,152944432,3708621,'557f5a480978ccdf66e7cf69747047c479f12f42fb42a3fe77c22f4470c9b577')
}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def norm(w):return unicodedata.normalize('NFC',w).lower()
def ipm(n,N,mode=D.ROUND_CEILING):return float((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
def union_counts(groups,scopes,N,unassigned,expected_groups):
    bykey=C.defaultdict(set)
    for i,keys in scopes.items():
        for k in keys:bykey[k].add(i)
    lower=C.Counter();upper=C.Counter();mass=0;number=0
    for v,n in groups:
        need(type(n) is int and n>0 and v and len(set(v))==len(v),'valid unique group')
        number+=1;mass+=n;v=set(v)
        hits=set().union(*(bykey.get(k,set()) for k in v))
        for i in hits:
            upper[i]+=n
            if v<=scopes[i]:lower[i]+=n
    need(number==expected_groups and mass+unassigned==N,'exact allocation token conservation')
    return {i:(lower[i],upper[i],min(N,upper[i]+unassigned)) for i in sorted(scopes)}
def read_groups(p):
    with gzip.open(p,'rt',encoding='utf8') as f:
        for line in f:yield json.loads(line)
def source_patch(a,c,s,manifest,scope_cache):
    k,N,U,pin=PINS[s];r=a.overlay/Path(s).stem;f=r/'refined-allocation-groups.jsonl.gz'
    receipt=load(r/'receipt.json')
    need(receipt['source']==s and receipt['groups']==k and receipt['eligible_denominator']==N and receipt['refined_unresolved_mass']==U and receipt['refined_groups_sha256']==pin and sha(f)==pin,'exact original count allocation ledger')
    m=manifest[s]
    l=m['language'];rows=[];scopes={}
    for i,lang,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? ORDER BY lexeme_id',(s,)):
        need(l==lang,'source language')
        scope=scope_cache[i]
        if scope is not None and not json.loads(ev).get('conflicts'):
            keys={norm(x) for x in scope['words']}
            if keys and all(x.isalpha() for x in keys):scopes[i]=keys
        rows.append((i,l,w,[lo,hi,pt,st],scope))
    counts=union_counts(read_groups(f),scopes,N,U,k)
    patches={};obs=[];stat=C.Counter()
    for i,l,w,prior,scope in rows:
        if i not in counts:
            new=[0.,None,None];state='subtitle_source_scope_unresolved';proof_counts=None
            stat['held_scope']+=1
        else:
            lo,hi,cap=counts[i]
            need(0<=lo<=hi<=cap<=N,'conditional allocation counts')
            new=[0.,ipm(cap,N),None];state=REV
            proof_counts=dict(known_candidate_group_count_lower=lo,known_candidate_group_count_upper=hi,
                possible_count_upper_including_all_unassigned_events=cap,
                known_candidate_head_IPM=[ipm(lo,N,D.ROUND_FLOOR),ipm(hi,N)],
                source_inventory_conditional_lexeme_IPM=new[:2])
            stat['scope_observed']+=1;stat['positive_known_lemma']+=bool(hi)
            stat['no_known_lemma_observation']+=not hi
        proof=dict(kind='conditional_allocation_inventory_with_unassigned_mass',source_scope=scope,counts=proof_counts,
                   source_group_sha256=pin,source_denominator=N,unassigned_eligible_count=U,
                   source_original_sha256=m['sha256'],prior_approved_sha256=m['adapted_sha256'],
                   conditional_on_enumerated_candidate_inventory=True,
                   candidate_inventory_not_proven_exhaustive=True,actual_lexical_IPM_certified=False,
                   sense_IPM_certified=False,source_replacement_experimental_only=True,
                   first_parse_allocation_removed=True)
        z=dict(lexeme=i,source=s,language=l,word=w,prior=prior,new=new,state=state,revision=REV,
               approved_sha256=m['adapted_sha256'],original_sha256=m['sha256'],proof=proof)
        patches[i,s]=z
        obs.append(dict(lexeme=i,language=l,word=w,source=s,prior_IPM=prior[:2],conditional_IPM=new[:2],proof=proof))
        stat['old_point_moved_to_history']+=prior[2] is not None
        stat['old_unknown_upper']+=prior[1] is None;stat['new_unknown_upper']+=new[1] is None
    meta=dict(source=s,source_revision=REV,previous_source_sha256=m['adapted_sha256'],corrected_source_sha256=pin,
        original_source_sha256=m['sha256'],format='allocation-group-jsonl-gzip',records=k,bytes=f.stat().st_size,
        denominator=N,assigned_candidate_count=N-U,unassigned_count=U,
        source_definition='exact count groups with one possible allocation of each eligible surface event; conditional on enumerated lemma candidates',
        candidate_inventory_not_proven_exhaustive=True,source_replacement_experimental_only=True,
        historical_source_preserved=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,
        source_group_path=Path(s).stem+'/refined-allocation-groups.jsonl.gz',
        statistics=dict(stat),production_changed=False)
    return patches,obs,meta
def reconcile(base,dst,versions):
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        cfg={s:dict(language=l,category=k) for s,l,k in db.execute('SELECT id,language,category FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in db.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'fixed source roster')
        freq={}
        for i,l,lo,hi,p in db.execute('SELECT id,language,F_lower,F_upper,payload FROM main.ipm_lexeme ORDER BY id'):
            cfg0={s:v for s,v in cfg.items() if v['language']==l};vv=vals[i]
            F,cats=recalc(cfg0,vv);need(equivalent(F,[lo,hi]),'independent F replay')
            m=metadata(cfg0,vv)
            x=refresh(p,m,cats,vv,[lo,hi]);y=refresh(db.execute('SELECT payload FROM main.stage643_frequency_replay WHERE lexeme_id=?',(i,)).fetchone()[0],m,cats,vv,[lo,hi])
            for z in (x,y):z.update(source_frequency_scope='experimental_conditional_source_allocation',actual_lexical_IPM_certified=False,sense_IPM_certified=False)
            db.execute('UPDATE ipm_lexeme SET payload=? WHERE id=?',(J(x),i))
            db.execute('UPDATE stage643_frequency_replay SET payload=? WHERE lexeme_id=?',(J(y),i))
            prior=list(db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone())
            freq[i]=dict(F=[lo,hi],prior=prior,typed=m['typed_frequency'])
        scope=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        for sid in (s for s, in db.execute('SELECT membership_id FROM binding')):
            x=freq[scope[sid]]
            db.execute('UPDATE binding SET F_lower=?,F_upper=?,typed_frequency=? WHERE membership_id=?',(*x['F'],int(x['typed']),sid))
        db.execute(f'CREATE TABLE {HISTORY}(projection TEXT NOT NULL,model TEXT NOT NULL,rank_payload TEXT NOT NULL,pool_payload TEXT NOT NULL,PRIMARY KEY(projection,model)) WITHOUT ROWID')
        stats={};rechecks=[]
        for t in RANKS:
            cnt=C.Counter()
            for model,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM orig.{t} r JOIN orig.{POOL} p ON p.model=r.model AND p.rank_table=? ORDER BY r.model',(t,)):
                r=json.loads(p0);q=json.loads(q0)
                db.execute(f'INSERT INTO {HISTORY} VALUES (?,?,?,?)',(t,model,p0,q0))
                prior=q['strict_recorded_representative']
                for x in r['documented_candidates']:
                    z=freq[x['lexeme']];need(equivalent(x['F'],z['prior']),'old rank candidate frequency')
                    x.update(F=z['F'],typed_frequency=z['typed'])
                for e in q['recorded_competitors']:
                    i=scope.get(e[1])
                    e[-1]=freq[i]['F'][1] if e[0]=='internal' and i in freq else 100.
                bounds,possible,winner=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
                floor=bounds[0];holds=[e for e in q['recorded_competitors'] if e[-1]>=floor]
                status='no_confirmed_candidate' if not possible else 'documented_intervals_overlap' if not winner else 'coverage_recheck_required'
                r.update(documented_representative=winner,possible_documented_representatives=possible,frequency_bounds=bounds,
                         global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=True,
                         current_recorded_pool_status=status,captured_representative_with_previous_coverage=None,
                         source_frequency_scope='experimental_conditional_source_allocation')
                r[STRICT]=None
                q.update(documented_representative=winner,possible_documented_representatives=possible,representative_F_lower=floor if winner else None,
                         strict_recorded_representative=None,status=status,unbounded_or_overlapping_recorded_competitors=holds,
                         coverage_complete=False,global_certified=False,source_frequency_scope='experimental_conditional_source_allocation')
                if prior:rechecks.append(dict(projection=t,model=model,previous_strict=prior,reason='subtitle source allocation version changed; previous proof preserved in history'))
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),model))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(q),t,model))
                cnt[status]+=1;cnt['conditional_documented_unique']+=winner is not None
            stats[t]=dict(cnt)
        # Historical model mirrors remain historical; the current bindings
        # and both ranking projections are the authoritative current data.
        db.execute(f'CREATE TABLE {VERSIONS}(source_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES ipm_source(id)) WITHOUT ROWID')
        for s,z in sorted(versions.items()):
            old=db.execute('SELECT * FROM orig.ipm_source WHERE id=?',(s,)).fetchone()
            need(old[3]==z['previous_source_sha256'],'prior approved source version')
            p=json.loads(old[5]);lock=p['lock'];need(lock['sha256']==old[3],'prior source metadata')
            db.execute(f'INSERT INTO {VERSIONS} VALUES (?,?)',(s,J(dict(z,previous_source_metadata=p))))
            p.update(frequency_revision=REV,original_approved_sha256=old[3],source_repair_experimental=True)
            lock.update(sha256=z['corrected_source_sha256'],bytes=z['bytes'],records=z['records'],sourceVersion=REV,
                        sourceFormat=z['format'],sourceGroupPath=z['source_group_path'],
                        normalizationDenominator=z['denominator'],unassignedTokenCount=z['unassigned_count'],
                        candidateInventoryNotProvenExhaustive=True)
            for k in ('cutoffIpm','minimumCount','minCount'):lock.pop(k,None)
            db.execute('UPDATE ipm_source SET sha256=?,payload=? WHERE id=?',(z['corrected_source_sha256'],J(p),s))
        db.commit()
        mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'ipm_source',VERSIONS,HISTORY}
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            if t not in mutable:
                for x,y in [('main','orig'),('orig','main')]:
                    need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
        for s,i,lo,hi in db.execute('SELECT b.membership_id,COALESCE(m.lexeme_id,p.lexeme_id),b.F_lower,b.F_upper FROM binding b LEFT JOIN membership m ON m.id=b.membership_id LEFT JOIN (SELECT id,MIN(lexeme_id) AS lexeme_id FROM ipm_scope GROUP BY id) p ON p.id=b.membership_id'):
            need(i==scope[s] and equivalent([lo,hi],freq[i]['F']),'current binding frequency')
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database integrity')
        return stats,rechecks,logical_hash(db,mutable),sum(z['typed'] for z in freq.values())
def run(a):
    parent=load(a.parent);manifest=load(a.manifest)
    need(parent['checkpoint']=='D332-D333' and parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base),'exact D332-D333 parent')
    need(len(manifest)==22 and {s for s in manifest if '/hermit_' in s}==set(PINS),'exact subtitle source roster')
    a.out.mkdir(parents=True,exist_ok=False)
    patches={};observations=[];versions={}
    with ro(a.base) as c:
        need(logical_hash(c,{'ipm_lexeme','stage643_frequency_replay','binding',*RANKS,PLEDGER})==PARENT,'current metadata state')
        scope_cache={i:up.proper_scope(c,i,l,w) for i,l,w in c.execute('SELECT id,language,word FROM ipm_lexeme ORDER BY id')}
        for s in sorted(PINS):
            need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(manifest[s]['adapted_sha256'],),'original subtitle version')
            p,o,v=source_patch(a,c,s,manifest,scope_cache)
            patches.update(p);observations.extend(o);versions[s]=v
        need(len(patches)==sum(1 for s, in c.execute('SELECT source_id FROM ipm_lexeme_source') if s in PINS),'every original subtitle source slot')
    f=a.out/'bounds.jsonl.gz';gz_write(f,(patches[k] for k in sorted(patches)))
    gz_write(a.out/'source-observations.jsonl.gz',observations)
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),
               corrections=len(patches),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patches.values()).items())},
               source_versions=versions,complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==audit['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):need(z==patches[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and cfg[z['source']]['sha256']==z['approved_sha256'],'exact prior source lock')
    dst=a.out/'D334.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['corrected_pairs']==len(patches) and rr['legacy_F_recomputed_without_source_changes']==0,'source census')
    ranks,rechecks,digest,typed=reconcile(a.base,dst,versions)
    with ro(dst) as c:
        unknown=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in rem)==unknown,'unknown census')
        need(logical_hash(c,{'stage643_v328_national_formation_scope_overlay'})=='1299156f6004787ed7badacb525080ee9c1029766d2bfe4e3ba1d94c96045f7e','historical formation preserved')
    revised={s:dict(v) for s,v in manifest.items()}
    for s,z in versions.items():
        revised[s].update(adapted_sha256=z['corrected_source_sha256'],previous_adapted_sha256=z['previous_source_sha256'],
            adapted_format=z['format'],source_group_path=z['source_group_path'],normalization_denominator=z['denominator'],
            unassigned_eligible_count=z['unassigned_count'],experimental=True,candidate_inventory_not_proven_exhaustive=True)
    write(a.out/'source-manifest-d334.json',revised);write(a.out/'source-versions.json',versions)
    write(a.out/'rank-recheck.json',rechecks)
    out=dict(checkpoint='D334',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,source_pairs=56650,lexemes=14440,
             all_nine_subtitle_source_slots_migrated=len(patches),source_versions=len(versions),source_statistics={s:v['statistics'] for s,v in versions.items()},
             allocation_groups=sum(v['records'] for v in versions.values()),eligible_token_mass=sum(v['denominator'] for v in versions.values()),
             unassigned_token_mass=sum(v['unassigned_count'] for v in versions.values()),experimental_unknown_upper=unknown,
             complete_conditional_profiles=typed,source_points=points,rank_status=ranks,prior_rank_rechecks=len(rechecks),remaining=rem,
             source_roster_unchanged=True,methodology_unchanged=True,conditional_source_projection_complete=True,
             accepted_source_checkpoint_preserved='D331-D333',experimental_only=True,actual_lexical_IPM_recovery_complete=False,
             candidate_inventory_not_proven_exhaustive=True,production_changed=False,global_certified=False,complete=False,
             integrity_check='ok',foreign_key_check='ok')
    write(a.out/'parent.json',out);print('D334_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','overlay','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
