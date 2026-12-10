#!/usr/bin/env python3
"""Replay source-locked D233 proof and atomically narrow eligible canonical IPM.

Frequency only. Never claim a sense frequency, never mutate membership or
historical evidence, never turn a newly identified candidate into a global
winner. All rows outside the exact changed lexemes/models must be unchanged.
"""
import collections,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
from scan import make_proof,open_ro,SRC,APP,RAW,LEX,POOL,LEDGER
from apply_bounds import J,need,sha,logical_hash,RANKS,documented
REV='d233-bnc-positive-native-lexical-envelope'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
def payload(c,t,k,v):
    a=c.execute(f'SELECT payload FROM {t} WHERE {k}=?',(v,)).fetchall()
    need(len(a)==1,'unique '+t)
    return json.loads(a[0][0])
def same(a,b):
    return isinstance(a,(list,tuple)) and len(a)==2 and all(abs(x-y)<=1e-10 for x,y in zip(a,b))
def run(base,parent,raw,lex,approved,out,proofpath,receipt):
    need(all(not p.exists() for p in (out,proofpath,receipt)),'output exists')
    oldsha=sha(base)
    proof=make_proof(base,parent,raw,lex,approved)
    with proofpath.open('x') as f:f.write(J(proof)+'\n')
    allp={x['lexeme']:x for x in proof['proposals']}
    need(len(allp)==len(proof['proposals']),'unique proof keys')
    held=collections.Counter()
    with open_ro(base) as old:
        scope={s:i for s,i in old.execute('SELECT id,lexeme_id FROM membership')}
        for s,i in old.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        byscope=collections.defaultdict(list)
        for s,i in scope.items():byscope[i].append(s)
        # All active frequency projections must be compatible with the exact
        # canonical prior. Keep legacy disagreements as explicit held cases.
        model_refs=collections.defaultdict(list)
        for mid,p in old.execute('SELECT id,payload FROM model'):
            m=json.loads(p)
            for x in m.get('candidates',[]):
                if x.get('lexeme') in allp:model_refs[x['lexeme']].append((mid,x.get('F')))
        rank_refs=collections.defaultdict(list)
        for t in RANKS:
            for mid,p in old.execute(f'SELECT model,payload FROM {t}'):
                m=json.loads(p)
                for x in m.get('documented_candidates',[]):
                    if x.get('lexeme') in allp:rank_refs[x['lexeme']].append((t,mid,x.get('F')))
        chosen={}
        for i,x in sorted(allp.items()):
            # Exact source-rescan provenance, even if it did not itself
            # establish a finite bound. Do not repair conflicting source rows.
            rows=old.execute('SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?',(i,SRC)).fetchall()
            if len(rows)!=1 or json.loads(rows[0][0]).get('source_sha256')!=APP:
                held['source_rescan_identity']+=1;continue
            if any(not same(f,x['old_F']) for _,f in model_refs[i]) or any(not same(f,x['old_F']) for _,_,f in rank_refs[i]):
                held['legacy_model_or_rank_frequency_disagreement']+=1;continue
            prior=x['prior']
            mr=old.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm FROM stage643_membership_ipm WHERE lexeme_id=? AND source_id=?',(i,SRC)).fetchall()
            if any(list(r)!=prior[:3] for r in mr):
                held['membership_source_disagreement']+=1;continue
            br=[(a,b) for s in byscope[i] for a,b in old.execute('SELECT F_lower,F_upper FROM binding WHERE membership_id=?',(s,))]
            dr=old.execute('SELECT F_lower,F_upper FROM direct_preferred_model WHERE lexeme_id=?',(i,)).fetchall()
            if any(not same(f,x['old_F']) for f in [*br,*dr]):
                held['binding_or_preferred_frequency_disagreement']+=1;continue
            chosen[i]=x
        original_unknown=old.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        original_total=old.execute('SELECT count(*) FROM ipm_lexeme_source').fetchone()[0]
        old_points=old.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        old_strict={t:old.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
        with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
            v=Path(tmp)/'index.sqlite';shutil.copyfile(base,v)
            with sqlite3.connect(v) as c:
                c.execute('PRAGMA foreign_keys=ON')
                c.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
                c.execute(f'CREATE TABLE {LEDGER}(lexeme_id TEXT NOT NULL,source_id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(lexeme_id,source_id) REFERENCES ipm_lexeme_source(lexeme_id,source_id)) WITHOUT ROWID')
                changed=collections.Counter()
                def update(t,sql,args,expected=None):
                    n=c.execute(f'UPDATE {t} '+sql,args).rowcount
                    if expected is not None:need(n==expected,'unexpected changed keys '+t)
                    changed[t]+=n
                for i,x in sorted(chosen.items()):
                    lo,hi,_=x['new'];F=x['new_F'];before=x['source_before'];after=x['source_after']
                    raw_ev,=c.execute('SELECT evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,SRC)).fetchone()
                    e=json.loads(raw_ev);pr=dict(evidence_id=f'{REV}:{i}:{SRC}',lexeme=i,source=SRC,
                        IPM=[lo,hi],prior_IPM=x['prior'][:2],source_sha256=APP,original_sha256=RAW,
                        source_native_proof=x,scope='positive_native_lexical_form_envelope',
                        sense_IPM_certified=False,lexical_point_IPM=None)
                    e.setdefault('proofs',[]).append(pr);e.update(IPM=[lo,hi],frequency_revision=REV)
                    update('ipm_lexeme_source','SET ipm_upper=?,state=?,evidence=? WHERE lexeme_id=? AND source_id=? AND ipm_upper IS NULL AND lexical_point_ipm IS NULL',(hi,REV,J(e),i,SRC),1)
                    update('stage643_membership_ipm','SET ipm_upper=?,state=? WHERE lexeme_id=? AND source_id=? AND ipm_upper IS NULL AND lexical_point_ipm IS NULL',(hi,REV,i,SRC))
                    for t,k in (('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')):
                        p=payload(c,t,k,i)
                        need(p['IPM']==before and same(p['F'],x['old_F']),'source profile changed')
                        p.update(F=F,source_F=F,IPM=after,categories=x['categories'],
                            source_bounds_complete=all(a[1] is not None for a in after.values()),frequency_revision=REV)
                        if t=='ipm_lexeme':
                            if isinstance(p.get('source_evidence'),list):p['source_evidence'].append(pr)
                            update(t,'SET F_lower=?,F_upper=?,payload=? WHERE id=?',(*F,J(p),i),1)
                        else:update(t,'SET payload=? WHERE lexeme_id=?',(J(p),i),1)
                    for s in byscope[i]:
                        update('binding','SET F_lower=?,F_upper=? WHERE membership_id=?',(*F,s))
                    for s,p0 in c.execute('SELECT scope,payload FROM direct_preferred_model WHERE lexeme_id=?',(i,)).fetchall():
                        p=json.loads(p0);p.update(F=F,F_upper=F[1],updated_F_upper=F[1])
                        update('direct_preferred_model','SET F_lower=?,F_upper=?,payload=? WHERE scope=?',(*F,J(p),s),1)
                    c.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(i,SRC,J(pr)))
                # Current model payloads: update only the candidate F field,
                # leaving the membership/derivation and working choices intact.
                for mid,p0 in old.execute('SELECT id,payload FROM model'):
                    p=json.loads(p0);before=J(p)
                    for x in p.get('candidates',[]):
                        if x.get('lexeme') in chosen:x['F']=chosen[x['lexeme']]['new_F']
                    if J(p)!=before:update('model','SET payload=? WHERE id=?',(J(p),mid),1)
                statuses=collections.defaultdict(collections.Counter)
                for t in RANKS:
                    for m,p0 in old.execute(f'SELECT model,payload FROM {t}'):
                        r=json.loads(p0)
                        q0,=old.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m)).fetchone()
                        q=json.loads(q0);before=J([r,q]);hit=False
                        for z in r['documented_candidates']:
                            if z['lexeme'] in chosen:z['F']=chosen[z['lexeme']]['new_F'];hit=True
                        for z in q['recorded_competitors']:
                            i=scope.get(z[1])
                            if z[0]=='internal' and i in chosen:
                                cap=min(z[-1],chosen[i]['new_F'][1])
                                if cap!=z[-1]:z[-1]=cap;hit=True
                        if not hit:continue
                        bounds,poss,win=documented({z['lexeme']:z['F'] for z in r['documented_candidates']})
                        floor=bounds[0];priorwin=r['documented_representative']
                        # Existing coverage may be reused for the unchanged
                        # documented head only. New head requires coverage audit.
                        recheck=bool(r[FLAG] or (win is not None and win!=priorwin))
                        holds=[z for z in q['recorded_competitors'] if z[-1]>=floor]
                        status=('no_confirmed_candidate' if not poss else 'documented_intervals_overlap' if not win else
                            'coverage_recheck_required' if recheck else 'recorded_competitor_not_strictly_bounded' if holds else
                            'unique_in_documented_and_current_recorded_pool')
                        strict=win if status=='unique_in_documented_and_current_recorded_pool' else None
                        need(q['strict_recorded_representative'] in (None,strict),'upper-only replay lost established winner')
                        need(not r['global_certified'] and not q['global_certified'],'unexpected global flag')
                        r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,
                            global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=recheck,
                            current_recorded_pool_status=status)
                        r[STRICT]=strict
                        if r.get('captured_representative_with_previous_coverage') not in (None,win):
                            r['captured_representative_with_previous_coverage']=None
                        q.update(documented_representative=win,possible_documented_representatives=poss,
                            representative_F_lower=floor if win else None,strict_recorded_representative=strict,status=status,
                            unbounded_or_overlapping_recorded_competitors=holds,coverage_complete=False,global_certified=False)
                        if J([r,q])!=before:
                            update(t,'SET payload=? WHERE model=?',(J(r),m),1)
                            update(POOL,'SET payload=? WHERE rank_table=? AND model=?',(J(q),t,m),1)
                            statuses[t][status]+=1
                c.commit()
                need(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not c.execute('PRAGMA foreign_key_check').fetchall(),'sqlite validation')
                for t, in old.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    n=changed[t]
                    for a,b in (('main','orig'),('orig','main')):
                        diff=f'SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
                        actual=c.execute(f'SELECT count(*) FROM ({diff})').fetchone()[0] if n else bool(c.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone())
                        # Frequency values can remain unchanged even when
                        # their source evidence changes (saturated score).
                        need(actual<=n if n else not actual,'unexpected diff '+t)
                    need(c.execute(f'SELECT count(*) FROM "{t}"').fetchone()==old.execute(f'SELECT count(*) FROM "{t}"').fetchone(),'row census '+t)
                after_unknown=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
                points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
                need(original_unknown-after_unknown==len(chosen) and points==old_points,'source interval/point census')
                need(not c.execute('''SELECT 1 FROM stage643_membership_ipm m JOIN ipm_lexeme_source a USING(lexeme_id,source_id)
                    JOIN '''+LEDGER+''' k USING(lexeme_id,source_id) WHERE m.ipm_lower<>a.ipm_lower OR m.ipm_upper IS NOT a.ipm_upper
                    OR m.lexical_point_ipm IS NOT a.lexical_point_ipm LIMIT 1''').fetchone(),'membership source synchronization')
                totals={t:c.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
                need(all(totals[t]>=old_strict[t] for t in RANKS),'strict winner count regression')
                summary=dict(source_pairs=original_total,unknown_before=original_unknown,unknown_after=after_unknown,
                    corrected_source_pairs=len(chosen),source_points=points,proof_proposals=len(allp),withheld_preflight=proof['withheld'],
                    withheld_integration=dict(held),scoped_winner_totals=totals,prior_scoped_winner_totals=old_strict,
                    changed_tables={t:n for t,n in changed.items() if n},changed_rank_statuses={t:dict(s) for t,s in statuses.items()},
                    proof_sha256=sha(proofpath),parent_physical_sha256=oldsha,logical_sha256=logical_hash(c,{t for t,n in changed.items() if n}|{LEDGER}),
                    complete=False,global_certified=False,production_changed=False,sense_points_added=0,integrity_check='ok',foreign_key_check='ok')
            os.replace(v,out)
    need(sha(base)==oldsha,'base changed')
    summary['physical_sha256']=sha(out)
    with receipt.open('x') as f:f.write(J(summary)+'\n')
    print(J(summary),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
