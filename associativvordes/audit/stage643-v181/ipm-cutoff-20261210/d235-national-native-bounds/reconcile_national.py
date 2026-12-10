"""Narrow exact national intervals while retaining established rosters.
Derived from the published D234 reconciliation; permit proven positive floors.
"""
import collections,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine_adapter import J,need,logical_hash,RANKS,documented
from frequency_profile_contract import has_contract
LANG={'de','en','ru'}
LEDGER='stage643_ipm_national_native_bounds_d235'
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
    with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        current_contract=has_contract(db)
        freq={};typed={}
        for i in sorted(lexemes):
            a=db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()
            b=db.execute('SELECT F_lower,F_upper FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()
            need(a and b and b[0]>=a[0]-1e-10 and b[1]<=a[1]+1e-10,f'nonwidening canonical replay {i}: {a} -> {b}')
            freq[i]=(list(a),list(b))
            if current_contract:typed[i]=bool(json.loads(db.execute('SELECT payload FROM main.ipm_lexeme WHERE id=?',(i,)).fetchone()[0])['typed_frequency'])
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
                        if current_contract:x['typed_frequency']=typed[i]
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
