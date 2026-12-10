#!/usr/bin/env python3
"""Integrate independently verified historical pre-lemma count allocations
into the D334 experimental source projection. Keep every accepted source
checkpoint and prior source version. No estimated head count is a gold
lexeme/sense frequency. Do not migrate a source with unverified historical
counts.
"""
import argparse,collections as C,decimal as D,gzip,importlib.util,json,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash,recalc
from frequency_profile_contract import profile_metadata
spec=importlib.util.spec_from_file_location('d334',H.parent/'ipm-subtitle-migration-d334-20261210/migrate.py')
d334=importlib.util.module_from_spec(spec);spec.loader.exec_module(d334)
from replay_archived import LOCK,SPEC
from prepare_native_de import DE,N as DE_N,PIN as DE_PIN,RAW as DE_RAW,PARSED as DE_PARSED,TYPED as DE_TYPED,UNASSIGNED as DE_UNASSIGNED
PARENT='c18e3e464046a6d505cfc24c23377fa46d99a93176913b26b51748cc0bf7b2b0'
LEDGER='stage643_ipm_archived_prelemma_d335'
VERSIONS='stage643_source_revisions_d335'
REV='d335-verified-archived-prelemma-conditional-allocation'
POOL='stage643_current_recorded_pool'
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def run(a):
    global PARENT,LEDGER,VERSIONS,REV
    parent=load(a.parent);manifest=load(a.manifest)
    parent_name=parent['checkpoint'];next_name='D335' if parent_name=='D334' else 'D336'
    oldledger=d334.LEDGER;oldversions=d334.VERSIONS;oldextra={d334.HISTORY}
    if parent_name=='D335':
        PARENT='c1cf41c38e8a1c503eb78318a59162451f446c6bd7f1cb2070fd6f920c193718'
        oldledger='stage643_ipm_archived_prelemma_d335';oldversions='stage643_source_revisions_d335';oldextra=set()
        LEDGER='stage643_ipm_archived_prelemma_d336';VERSIONS='stage643_source_revisions_d336';REV='d336-verified-spanish-archived-prelemma-allocation'
    need(parent_name in ('D334','D335') and parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base),'immutable parent')
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};observations=[];versions={}
    with ro(a.base) as c:
        oldtables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,oldledger,'ipm_source',oldversions}|oldextra
        need(logical_hash(c,oldtables)==PARENT,'exact parent logical state')
        for folder in a.recovered:
            r=load(folder/'receipt.json');s=r['source'];l=s.split('/')[0]
            native=s==DE
            need((native or l in SPEC and SPEC[l][0]==s) and s not in versions,'one exact archived or native contextual source')
            if native:
                N,pin=DE_N,DE_PIN;commit='525f9b560de45753a5ea01069454e72e9aa541c6';blob=None
                nr=r['native_contextual_source_receipt']
                need(r['complete_native_contextual_recovery'] and nr['full_published_surface_count_parity_verified'] and nr['source_archive_sha256']==DE_RAW and nr['parsed_archive_sha256']==DE_PARSED and nr['output_sha256']['typed-surface-lemma-counts.jsonl.gz']==DE_TYPED and nr['output_sha256']['unassigned-surface-counts.jsonl.gz']==DE_UNASSIGNED,'exact German native source receipt')
                tp=folder/'contextual-typed-counts.jsonl.gz';need(sha(tp)==r['native_typed_counts_sha256'],'native typed observation hash')
                typed=C.defaultdict(list);mass=0
                with gzip.open(tp,'rt',encoding='utf8') as g:
                    for line in g:
                        z=json.loads(line);need(type(z['count']) is int and z['count']>0,'native typed count');typed[z['lemma']].append(z);mass+=z['count']
                need(mass==nr['native_annotation_tokens'],'all contextual annotation tokens')
            else:
                _,N,pin=SPEC[l];commit,blob,_=LOCK[l]
            need(r['complete_surface_replay'] and r['all_historical_rows_native_verified'] and r['rounding_disagreements']==0,'every archived count independently native verified')
            if l=='es':need(r['historical_native_count_rule_verified_all_rows'] and r['native_count_statistics']['mode_verified_historical_native_rule']==r['historical_surface_rows'],'complete exact historical Spanish count vector')
            need(r['historical_prelemma_commit']==commit and r['historical_prelemma_blob']==blob and r['historical_denominator']==N==r['historical_reconstructed_mass']==r['denominator'],'historical source identity')
            need(r['source_sha256']==pin==manifest[s]['sha256'] and r['approved_sha256']==manifest[s]['adapted_sha256'],'original approved source')
            need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(r['approved_sha256'],),'current source lock')
            f=folder/'allocation-groups.jsonl.gz';newsha=sha(f)
            need(newsha==r['allocation_groups_sha256'],'group inventory hash')
            U=r['unassigned_eligible_count'];scopes={};rows=[]
            for i,lang,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? ORDER BY lexeme_id',(s,)):
                need(lang==l,'source language')
                scope=d334.up.proper_scope(c,i,l,w)
                if scope and not json.loads(ev).get('conflicts'):
                    ks={d334.norm(x) for x in scope['words']}
                    if ks and all(x.isalpha() for x in ks):scopes[i]=ks
                rows.append((i,l,w,[lo,hi,pt,st],scope))
            counts=d334.union_counts(d334.read_groups(f),scopes,N,U,r['groups'])
            stat=C.Counter()
            for i,l,w,prior,scope in rows:
                if i not in counts:
                    new=[0.,None,None];state='archived_source_scope_unresolved';pc=None;stat['scope_held']+=1
                else:
                    lo,hi,cap=counts[i];need(0<=lo<=hi<=cap<=N,'conditional counts')
                    new=[0.,d334.ipm(cap,N),None];state=REV
                    pc=dict(known_candidate_group_lower=lo,known_candidate_group_upper=hi,conditional_count_upper_including_unassigned=cap,
                            candidate_inventory_IPM=[d334.ipm(lo,N,D.ROUND_FLOOR),d334.ipm(hi,N)],conditional_lexeme_IPM=new[:2])
                    stat['scoped']+=1;stat['observed_lemma']+=bool(hi)
                proof=dict(kind='exact_contextual_observation_and_residual_allocation' if native else 'independently_native_verified_historical_prelemma_count_inventory',source_scope=scope,counts=pc,
                    historical_prelemma_commit=commit,historical_prelemma_blob=blob,historical_prelemma_sha256=r['historical_prelemma_sha256'],
                    original_source_sha256=pin,prior_source_sha256=r['approved_sha256'],allocation_groups_sha256=newsha,
                    denominator=N,unassigned_eligible_count=U,candidate_inventory_not_proven_exhaustive=True,
                    actual_lexical_IPM_certified=False,sense_IPM_certified=False,source_replacement_experimental_only=True)
                if native and i in scopes:
                    native_rows=[z for h in sorted(scopes[i]) for z in typed.get(h,[])]
                    native_count=sum(z['count'] for z in native_rows)
                    proof.update(native_contextual_observed_labels=native_rows,native_contextual_observed_head_count=native_count,
                        native_contextual_observed_head_IPM=d334.ipm(native_count,N,D.ROUND_HALF_UP),
                        native_annotation_not_gold=True,native_contextual_unassigned_count=r['native_contextual_unassigned_count'],
                        native_typed_counts_sha256=r['native_typed_counts_sha256'])
                z=dict(lexeme=i,source=s,language=l,word=w,prior=prior,new=new,state=state,revision=REV,approved_sha256=r['approved_sha256'],original_sha256=pin,proof=proof)
                patch[i,s]=z;observations.append(dict(lexeme=i,word=w,source=s,prior=prior[:2],conditional_IPM=new[:2],proof=proof))
                stat['old_unknown']+=prior[1] is None;stat['new_unknown']+=new[1] is None;stat['old_point_preserved_in_history']+=prior[2] is not None
            need(len(rows)==c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE source_id=?',(s,)).fetchone()[0],'complete source slot roster')
            versions[s]=dict(source=s,source_revision=REV,previous_source_sha256=r['approved_sha256'],corrected_source_sha256=newsha,
                original_source_sha256=pin,format='allocation-group-jsonl-gzip',records=r['groups'],bytes=f.stat().st_size,
                denominator=N,unassigned_count=U,assigned_candidate_count=N-U,
                source_definition='exact historical eligible surface counts; one conditional allocation per recorded candidate event',
                source_group_path=l+'/allocation-groups.jsonl.gz',historical_prelemma_commit=commit,historical_prelemma_blob=blob,
                historical_prelemma_sha256=r['historical_prelemma_sha256'],historical_rows=r['historical_surface_rows'],
                all_historical_rows_native_verified=True,candidate_inventory_not_proven_exhaustive=True,
                source_replacement_experimental_only=True,historical_source_preserved=True,actual_lexical_IPM_certified=False,
                sense_IPM_certified=False,statistics=dict(stat),production_changed=False)
            if native:
                versions[s].update(native_contextual_recovery=True,native_annotation_not_gold=True,
                    contextual_observed_tokens=r['native_contextual_observed_count'],contextual_unassigned_tokens=r['native_contextual_unassigned_count'],
                    native_typed_counts_sha256=r['native_typed_counts_sha256'],raw_archive_sha256=DE_RAW,parsed_archive_sha256=DE_PARSED)
    need(patch,'nonempty verified source migration')
    f=a.out/'bounds.jsonl.gz';d334.gz_write(f,(patch[k] for k in sorted(patch)))
    d334.gz_write(a.out/'source-observations.jsonl.gz',observations)
    au=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),corrections=len(patch),
        sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},source_versions=versions,complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,au)
    def ac(x,m,mp):need(x==au and m==manifest and sha(mp)==au['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and cfg[z['source']]['sha256']==z['approved_sha256'],'exact prior row')
    dst=a.out/(next_name+'.sqlite')
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['corrected_pairs']==len(patch) and rr['legacy_F_recomputed_without_source_changes']==0,'all source slots updated')
    with sqlite3.connect(dst.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        db.execute(f'CREATE TABLE {VERSIONS}(source_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(source_id) REFERENCES ipm_source(id)) WITHOUT ROWID')
        for s,z in sorted(versions.items()):
            old=db.execute('SELECT * FROM orig.ipm_source WHERE id=?',(s,)).fetchone()
            need(old[3]==z['previous_source_sha256'],'prior source identity')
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
        cfg={s:dict(language=l,category=k) for s,l,k in db.execute('SELECT id,language,category FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in db.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'fixed full roster')
        for i,l,lo,hi,p in db.execute('SELECT id,language,F_lower,F_upper,payload FROM ipm_lexeme'):
            cc={s:v for s,v in cfg.items() if v['language']==l};F,cats=recalc(cc,vals[i]);m=profile_metadata(cc,vals[i])
            x=json.loads(p)
            need(d334.equivalent(F,[lo,hi]) and d334.equivalent(x['weighted_IPM'],m['weighted_IPM']) and x['typed_frequency']==m['typed_frequency'],'complete F and metadata replay')
        for t in RANKS:
            for model,p in db.execute(f'SELECT model,payload FROM {t}'):
                x=json.loads(p)
                for z in x['documented_candidates']:
                    v=db.execute('SELECT F_lower,F_upper,payload FROM ipm_lexeme WHERE id=?',(z['lexeme'],)).fetchone()
                    need(d334.equivalent(z['F'],list(v[:2])) and z['typed_frequency']==json.loads(v[2])['typed_frequency'],'current rank candidate F')
                need(not x['global_certified'],'no global certificate')
        for t in ('ipm_lexeme_source','ipm_source'):
            cols='source_id' if t=='ipm_lexeme_source' else 'id'
            marks=','.join('?'*len(versions))
            for x,y in [('main','orig'),('orig','main')]:
                need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}.{t} WHERE {cols} NOT IN ({marks}) EXCEPT SELECT * FROM {y}.{t} WHERE {cols} NOT IN ({marks})) LIMIT 1',(*versions,*versions)).fetchone() is None,'unrelated source unchanged')
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database integrity')
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'ipm_source',VERSIONS}
        digest=logical_hash(db,tables)
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        unknown=sum(x['unknown'] for x in rem)
    revised={s:dict(v) for s,v in manifest.items()}
    for s,z in versions.items():
        revised[s].update(adapted_sha256=z['corrected_source_sha256'],previous_adapted_sha256=z['previous_source_sha256'],
            adapted_format=z['format'],source_group_path=z['source_group_path'],normalization_denominator=z['denominator'],
            unassigned_eligible_count=z['unassigned_count'],experimental=True,candidate_inventory_not_proven_exhaustive=True)
    write(a.out/('source-manifest-'+next_name.lower()+'.json'),revised);write(a.out/'source-versions.json',versions)
    out=dict(checkpoint=next_name,parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,source_pairs=56650,lexemes=14440,
             all_verified_archived_source_slots_migrated=len(patch),source_versions=len(versions),statistics={s:v['statistics'] for s,v in versions.items()},
             experimental_unknown_upper=unknown,previous_experimental_unknown_upper=parent['experimental_unknown_upper'],
             remaining=rem,accepted_source_checkpoint_preserved='D331-D333',experimental_only=True,actual_lexical_IPM_recovery_complete=False,
             candidate_inventory_not_proven_exhaustive=True,methodology_unchanged=True,source_roster_unchanged=True,
             production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok')
    write(a.out/'parent.json',out);print(next_name+'_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--recovered',type=Path,nargs='+',required=True);run(p.parse_args())
