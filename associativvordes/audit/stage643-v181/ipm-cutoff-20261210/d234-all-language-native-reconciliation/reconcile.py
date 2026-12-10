#!/usr/bin/env python3
"""Merge the already verified Romance slices of both D182 source replays into D233.
No new frequency assumptions: original proof, exact scope and source locks.
"""
import argparse,collections,gzip,importlib.util,json,math,sqlite3,sys
from pathlib import Path
C=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(C))
from apply_bounds import J,need,apply,logical_hash,RANKS,sha,documented
PARENT='059a36a4cf4a3661175ab3312622022f4ab56daa25f2ed8586882e1943a5445d'
PARENT_LEDGER='stage643_bnc_canonical_envelopes_d233'
LEDGER='stage643_ipm_romance_verified_merge_d234'
REV='d234-romance-verified-native-wikiform-reconciliation'
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
PACKS=[
 ('ipm-recovery-d182',16369853771,'ac013abb03286efa585f1398cc1f079aca6f6c0d4e4692c41802cc3d8d4904eb','b3de1effa529eccf952e046365f7c0b0f508f9f2c9300bf6e25dd6ec5de9ee61',561,341),
 ('ipm-recovery-d182-wikiforms',16369663920,'57987f0da8e21d78f26a259d719b4fbca4ae65e578f4b333b240347bb601a8e6','395eabfe275f3ed6afafa22e3b0453f94ca1326846b80aa6a62c57b30226076b',180,50)]
LANG={'fr','es','it'}
KINDS={'source_native_closed_recorded_paradigm_prefix_envelope',
 'archive_display_gloss_lookup_approved_lemma_envelope','positive_native_recorded_head_envelope',
 'complete_CORPES_native_form_parent_envelope','complete_CORPES_recorded_paradigm_absence',
 'complete_LIFCACH_native_recorded_lemma_envelope','complete_LIFCACH_recorded_paradigm_absence'}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load_upstream(name):
    p=C.parent.parent/'experimental-index'/name/'replay.py'
    spec=importlib.util.spec_from_file_location(name.replace('-','_'),p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def collect(dirs):
    rows={};mods={};provenance={}
    for d,(name,artifact,pack,logical,total,romance) in zip(dirs,PACKS):
        p=d/'bounds.jsonl.gz';receipt=json.loads((d/'integration-receipt.json').read_text())
        need(sha(p)==pack and receipt['patch_sha256']==pack and receipt['logical_delta_sha256']==logical
            and receipt['corrected_pairs']==total and receipt['integrity_check']==receipt['foreign_key_check']=='ok'
            and not receipt['production_changed'] and not receipt['global_certified'],'upstream evidence lock')
        with gzip.open(p,'rt',encoding='utf-8') as f:z=[json.loads(line) for line in f]
        need(len(z)==len({(x['lexeme'],x['source']) for x in z})==total,'upstream census')
        subset=[x for x in z if x['language'] in LANG]
        need(len(subset)==romance,'Romance slice census')
        mods[name]=load_upstream(name)
        provenance[name]=dict(artifact=artifact,patch_sha256=pack,logical_sha256=logical,total=total,romance=romance)
        for x in subset:
            k=(x['lexeme'],x['source']);need(k not in rows,'overlapping upstream proof key')
            rows[k]=(name,x)
    return rows,mods,provenance

POOL='stage643_current_recorded_pool'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
GOOD='unique_in_documented_and_current_recorded_pool'
def same(a,b):
    return isinstance(a,(list,tuple)) and len(a)==2 and all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def reconcile_rank_scope(base,target,lexemes):
    """Retain all prior adjudications; the generic replay is source-only here.

    Restore both exact D233 rank projections before updating only affected
    current canonical candidates/recorded internal edges. A narrowing cannot
    invalidate a prior certified roster. Never re-open disposed external edges.
    """
    with sqlite3.connect(target) as db:
        db.execute('pragma foreign_keys=on')
        db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        freq={}
        for i in sorted(lexemes):
            a=db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()
            b=db.execute('SELECT F_lower,F_upper FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()
            need(a and b and abs(a[0]-b[0])<=1e-10 and b[1]<=a[1]+1e-10,f'upper-only canonical replay {i}: {a} -> {b}')
            freq[i]=(list(a),list(b))
        scope=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        db.execute(f"""UPDATE {POOL} AS m SET payload=(SELECT o.payload FROM orig.{POOL} o WHERE o.rank_table=m.rank_table AND o.model=m.model)
          WHERE payload<>(SELECT o.payload FROM orig.{POOL} o WHERE o.rank_table=m.rank_table AND o.model=m.model)""")
        stats={};touched={}
        for t in RANKS:
            db.execute(f"""UPDATE {t} AS m SET payload=(SELECT o.payload FROM orig.{t} o WHERE o.model=m.model)
              WHERE payload<>(SELECT o.payload FROM orig.{t} o WHERE o.model=m.model)""")
            cnt=collections.Counter();touch=set()
            for m,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM orig.{t} r JOIN orig.{POOL} p ON p.model=r.model AND p.rank_table=? ORDER BY r.model',(t,)):
                r=json.loads(p0);q=json.loads(q0);hit=False
                for x in r['documented_candidates']:
                    i=x['lexeme']
                    if i in freq:
                        need(same(x['F'],freq[i][0]),'documented candidate prior F mismatch')
                        x['F']=freq[i][1];hit=True
                oldhold={(x[0],x[1]) for x in q['unbounded_or_overlapping_recorded_competitors']}
                for e in q['recorded_competitors']:
                    i=scope.get(e[1])
                    if e[0]=='internal' and i in freq:
                        cap=min(e[-1],freq[i][1][1])
                        if cap!=e[-1]:e[-1]=cap;hit=True
                if not hit:continue
                need(r.get('language') in LANG and q.get('language') in LANG,'unrelated-language candidate drift')
                touch.add(m)
                bounds,poss,win=documented({x['lexeme']:x['F'] for x in r['documented_candidates']})
                floor=bounds[0];priorwin=r['documented_representative']
                priorstrict=q['strict_recorded_representative'];priorstatus=q['status']
                need(not r['global_certified'] and not q['global_certified'],'unexpected global flag')
                holds=[e for e in q['recorded_competitors'] if (e[0],e[1]) in oldhold and e[-1]>=floor]
                # Prior dispositions may be stronger than the original
                # recorded competitor envelope. Never resurrect them.
                if priorstrict is not None:
                    need(win==priorstrict and priorstatus==GOOD and not holds,'narrowing cannot lose prior scoped winner')
                    strict=priorstrict;status=priorstatus;flag=bool(r[FLAG])
                else:
                    flag=bool(r[FLAG] or priorstatus=='coverage_recheck_required' or (win is not None and win!=priorwin))
                    if not poss:status='no_confirmed_candidate'
                    elif not win:status='documented_intervals_overlap'
                    elif flag:status='coverage_recheck_required'
                    elif holds:status='recorded_competitor_not_strictly_bounded'
                    elif priorstatus=='recorded_competitor_not_strictly_bounded' and win==priorwin:
                        status=GOOD
                    else:
                        # A missing or ambiguous historical roster is not
                        # sufficient proof for a new representative.
                        flag=True;status='coverage_recheck_required'
                    strict=win if status==GOOD else None
                r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,
                         global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=flag,
                         current_recorded_pool_status=status)
                r[STRICT]=strict
                if r.get('captured_representative_with_previous_coverage') not in (None,win):
                    r['captured_representative_with_previous_coverage']=None
                q.update(documented_representative=win,possible_documented_representatives=poss,
                         representative_F_lower=floor if win else None,strict_recorded_representative=strict,status=status,
                         unbounded_or_overlapping_recorded_competitors=holds,coverage_complete=False,global_certified=False)
                db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(r),m))
                db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m))
                cnt['affected_models']+=1;cnt['new_scoped_winners']+=bool(strict and not priorstrict);cnt[status]+=1
            # Verify all untouched keys exactly and every previously certified
            # representative individually, not just aggregate counts.
            for m,p,q in db.execute(f'SELECT o.model,o.payload,n.payload FROM orig.{t} o JOIN main.{t} n USING(model)'):
                if m not in touch:need(p==q,'unrelated rank changed')
                old,new=json.loads(p),json.loads(q)
                if old.get(STRICT) is not None:need(old[STRICT]==new.get(STRICT),'prior exact representative lost')
            for m,p,q in db.execute(f'SELECT o.model,o.payload,n.payload FROM orig.{POOL} o JOIN main.{POOL} n USING(rank_table,model) WHERE o.rank_table=?',(t,)):
                if m not in touch:need(p==q,'unrelated pool changed')
            cnt['scoped_winner_total']=db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
            cnt['prior_scoped_winner_total']=db.execute(f'SELECT count(*) FROM orig.{POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0]
            need(cnt['scoped_winner_total']>=cnt['prior_scoped_winner_total'],'scoped winner count regression')
            stats[t]=dict(cnt);touched[t]=touch
        model_updates=0;legacy=[]
        for m,p in db.execute('SELECT id,payload FROM orig.model'):
            x=json.loads(p);changed=False
            for z in x.get('candidates',[]):
                i=z.get('lexeme')
                if i not in freq:continue
                if not same(z.get('F'),freq[i][0]):
                    legacy.append([m,i]);continue
                z['F']=freq[i][1];changed=True
            if changed and J(x)!=p:
                db.execute('UPDATE model SET payload=? WHERE id=?',(J(x),m));model_updates+=1
        db.commit()
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'post-reconciliation integrity')
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,LEDGER,'model'}
        return stats,model_updates,legacy,logical_hash(db,tables)

def run(a):
    parent=json.loads(a.parent.read_text())
    need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT and
         parent['unknown_after']==2727 and parent['corrected_source_pairs']==39,'D233 parent lock')
    need(sha(a.manifest)==MANIFEST,'source manifest lock')
    manifest=json.loads(a.manifest.read_text())
    rows,mods,provenance=collect((a.native,a.wiki))
    retained=[];held=[];covered=[];original={}
    with ro(a.base) as c:
        need(logical_hash(c,set(parent['changed_tables'])|{PARENT_LEDGER})==PARENT,'D233 logical lock')
        before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        need(before==parent['unknown_after'],'current residual census')
        for k,(name,z) in sorted(rows.items()):
            r=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',k).fetchone()
            need(r is not None and tuple(r[4:6])==(z['language'],z['word']),'exact canonical key and identity')
            s=z['source'];h,lang=c.execute('SELECT sha256,language FROM ipm_source WHERE id=?',(s,)).fetchone()
            need(h==z['approved_sha256']==manifest[s]['adapted_sha256'] and lang==z['language']
                and z['original_sha256']==manifest[s]['sha256'],'approved/original source identity')
            pr=z['proof'];cap=z['new'][1]
            need(pr['kind'] in KINDS and not pr['sense_IPM_certified'] and pr['source_native_recorded_scope_only']
                and z['new'][0]==z['prior'][0] and z['prior'][1] is None and z['prior'][2] is None
                and z['new'][2] is None and math.isfinite(cap) and cap>=z['new'][0],'source-native proof scope')
            if mods[name].proper_scope(c,z['lexeme'],z['language'],z['word'])!=pr['scope_identity']:
                held.append([*k,'scope_changed']);continue
            if json.loads(r[-1]).get('conflicts'):
                held.append([*k,'current_source_conflict']);continue
            if r[1] is not None:
                if r[1]<=cap:covered.append([*k,'equal_or_tighter_current_upper'])
                else:held.append([*k,'prior_finite_interval_requires_separate_reconciliation'])
                continue
            if list(r[:4])!=z['prior']:
                held.append([*k,'prior_row_changed']);continue
            x=json.loads(J(z))
            x['proof']['upstream_replay']=provenance[name]
            retained.append(x);original[k]=(name,z)
        need(len(retained)+len(held)+len(covered)==len(rows),'all upstream rows dispositioned')
    need(retained,'no new verified pairs')
    a.out.mkdir(parents=True,exist_ok=False)
    patch=a.out/'bounds.jsonl.gz'
    with patch.open('wb') as stream,gzip.GzipFile(fileobj=stream,mode='wb',mtime=0,filename='') as g:
        for x in retained:g.write((J(x)+'\n').encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=MANIFEST,correction_sha256=sha(patch),
        corrections=len(retained),sources={k:dict(changed=v) for k,v in sorted(collections.Counter(x['source'] for x in retained).items())},
        previous_unknown=before,upstream_provenance=provenance,already_bounded=covered,held=held,
        by_language=dict(collections.Counter(x['language'] for x in retained)),complete=False)
    ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n')
    expected={(x['lexeme'],x['source']):x for x in retained}
    def auditcheck(x,m,mp):
        need(x==audit and m==manifest and sha(mp)==MANIFEST,'reconciliation audit lock')
    def rowcheck(x,r,cfg,m,au,db):
        k=(x['lexeme'],x['source']);name,z=original[k]
        need(x==expected[k] and r is not None and list(r[:4])==z['prior'] and tuple(r[4:6])==(z['language'],z['word'])
            and not json.loads(r[-1]).get('conflicts') and cfg[k[1]]['sha256']==z['approved_sha256'],'reconciliation exact prior')
        need(mods[name].proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'reconciliation scope drift')
    target=a.out/'corrected.sqlite'
    rr=apply(a.base,patch,ap,a.manifest,target,a.out/'source-staging-receipt.json',
         policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck))
    need(rr['unknown_upper']==before-len(retained) and rr['corrected_pairs']==len(retained)
        and rr['source_points']==parent['source_points'] and rr['legacy_F_recomputed_without_source_changes']==0,
        'source-only stage regression')
    rank_stats,model_updates,legacy_model_F,final_logical=reconcile_rank_scope(a.base,target,{z['lexeme'] for z in retained})
    with ro(target) as c:
        c.execute('ATTACH DATABASE ? AS orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        # The main D232/D233 national reconciliation must remain intact.
        for t in RANKS:
            for a1,a2 in (('main','orig'),('orig','main')):
                need(not c.execute(f"""SELECT 1 FROM (
                    SELECT model,payload FROM {a1}.{t} WHERE json_extract(payload,'$.language') IN ('en','de','ru')
                    EXCEPT SELECT model,payload FROM {a2}.{t} WHERE json_extract(payload,'$.language') IN ('en','de','ru'))
                    LIMIT 1""").fetchone(),'unrelated national rank drift '+t)
        residual=[dict(source=s,language=l,unknown=n) for s,l,n in c.execute('SELECT source_id,language,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY source_id,language ORDER BY source_id')]
        need(sum(x['unknown'] for x in residual)==rr['unknown_upper'],'remaining source census')
        summary=dict(corrected_source_pairs=len(retained),source_pairs=rr['source_pairs'],unknown_before=before,
            unknown_after=rr['unknown_upper'],exact_F=rr['exact_F'],source_points=rr['source_points'],
            by_language=audit['by_language'],already_bounded=len(covered),held=len(held),rank_status=rank_stats,
            model_payload_updates=model_updates,legacy_model_frequency_disagreements=legacy_model_F,
            production_changed=False,global_certified=False,complete=False,physical_sha256=sha(target),
            logical_sha256=final_logical,integrity_check=rr['integrity_check'],foreign_key_check=rr['foreign_key_check'])
    (a.out/'remaining.json').write_text(J(residual)+'\n')
    (a.out/'parent.json').write_text(J(summary)+'\n')
    (a.out/'integration-receipt.json').write_text(J(summary)+'\n')
    print('D234_SUMMARY',J(summary),flush=True)
    print('D234_RESIDUAL',J(residual),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','parent','native','wiki','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
