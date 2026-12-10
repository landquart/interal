#!/usr/bin/env python3
"""Exhaustive current source audit, not a frequency imputation.

Separate active exact memberships and archive-only rows; replay all canonical
frequency intervals under approved formula and verify the current projections.
Create a machine-readable residual queue and inspect already retained exact
source observations and evidence for reusable positive routes.
"""
import collections as C,hashlib,json,math,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from apply_bounds import J,need,sha,recalc,RANKS,logical_hash
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_national_recorded_rosters_d253'
PARENT='7dd8c00983e92241fb05322613b03cdf4ee6152a5c55405edd446096477a1668'
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def main(base,parent,out):
    p=json.loads(parent.read_bytes())
    need(p['physical_sha256']==sha(base) and p['logical_sha256']==PARENT,'D253 parent')
    out.mkdir(parents=True,exist_ok=False)
    with ro(base) as db:
        need(logical_hash(db,{POOL,*RANKS,LEDGER})==PARENT,'D253 logical state')
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        cfg={s:dict(language=l,category=k,sha256=h,available=a) for s,l,k,h,a in db.execute('SELECT id,language,category,sha256,available FROM ipm_source')}
        bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}}
        source_rows=C.defaultdict(dict);profiles={};errors=C.Counter();sample=C.defaultdict(list)
        def err(k,x):
            errors[k]+=1
            if len(sample[k])<12:sample[k].append(x)
        for i,s,a,b,pt in db.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm FROM ipm_lexeme_source'):
            need(s not in source_rows[i],'duplicate exact source key')
            source_rows[i][s]=[a,b]
            need(a>=0 and (b is None or b>=a) and (pt is None or a==b==pt),'source interval invariant')
        for i,l,w,a,b,z in db.execute('SELECT id,language,word,F_lower,F_upper,payload FROM ipm_lexeme'):
            x=json.loads(z); f,cats=recalc(bylang[l],source_rows[i]);profiles[i]=dict(language=l,word=w,F=[a,b],typed=x['typed_frequency'])
            if any(abs(u-v)>1e-10 for u,v in zip(f,[a,b])):err('canonical_F_replay',[i,l,w,[a,b],f])
            if x.get('IPM')!=source_rows[i]:err('canonical_source_payload',[i,l,w])
        need(len(profiles)==14440 and sum(map(len,source_rows.values()))==56650,'complete canonical roster')
        scope={s:i for s,i in db.execute('SELECT id,lexeme_id FROM membership')}
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        bindings=C.defaultdict(set)
        for s,m,a,b,t in db.execute('SELECT membership_id,model_id,F_lower,F_upper,typed_frequency FROM binding'):
            i=scope[s];bindings[i].add(m);x=profiles[i]
            if any(abs(u-v)>1e-10 for u,v in zip(x['F'],[a,b])) or bool(t)!=bool(x['typed']):err('current_binding_F_or_typed',[s,i,m,[a,b],x['F']])
        for i,s,a,b,pt,st,aa,bb,ppt,sst in db.execute('''SELECT m.lexeme_id,m.source_id,m.ipm_lower,m.ipm_upper,m.lexical_point_ipm,m.state,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state FROM stage643_membership_ipm m JOIN ipm_lexeme_source a USING(lexeme_id,source_id)'''):
            if (a,b,pt)!=(aa,bb,ppt):err('membership_source_projection',[i,s,[a,b,pt],[aa,bb,ppt]])
        relevant=C.defaultdict(list);rank_status={}
        for t in RANKS:
            counts=C.Counter()
            for m,p0,q0 in db.execute(f'SELECT r.model,r.payload,p.payload FROM {t} r JOIN {POOL} p ON p.rank_table=? AND p.model=r.model',(t,)):
                r,q=map(json.loads,(p0,q0));status=q['status'];counts[status]+=1
                for x in r['documented_candidates']:
                    i=x['lexeme'];z=profiles[i]
                    if any(abs(u-v)>1e-10 for u,v in zip(z['F'],x['F'])) or bool(z['typed'])!=bool(x['typed_frequency']):err('live_rank_F_or_typed',[t,m,i,x['F'],z['F']])
                    if t==RANKS[0]:relevant[i].append([m,status,q.get('strict_recorded_representative')])
                if q.get('strict_recorded_representative')!=r.get('strict_representative_within_documented_and_recorded_residual_pool'):err('rank_projection_representative',[t,m])
            rank_status[t]=dict(counts)
        unknown=[];buckets=C.defaultdict(C.Counter);obs_states=C.Counter();proof_kinds=C.Counter();positive=[]
        for i,s,l,w,a,b,pt,st,ev,ob in db.execute('''SELECT a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b USING(lexeme_id,source_id) WHERE a.ipm_upper IS NULL ORDER BY a.language,a.source_id,a.lexeme_id'''):
            x=json.loads(ev);o=json.loads(ob) if ob else {}
            active=bool(bindings[i]);models=sorted(bindings[i]);p=profiles[i]
            # One source interval is never a separate candidate or membership.
            if not active:impact='archive_or_unbound'
            elif relevant[i] and all(z[2] is not None for z in relevant[i]):impact='all_live_recorded_models_already_strict'
            elif not relevant[i]:impact='binding_without_documented_rank_candidate'
            else:impact='open_current_model'
            # Maximum sensitivity is hypothetical, not an assigned frequency.
            ipm={k:list(v) for k,v in source_rows[i].items()};ipm[s][1]=a
            f0,_=recalc(bylang[l],ipm)
            d=dict(lexeme=i,source=s,language=l,word=w,lower=a,source_state=st,observation_state=o.get('state'),active_binding=active,models=models,
                rank_context=relevant[i],impact=impact,F=p['F'],hypothetical_F_upper_if_source_fixed_at_lower=f0[1],
                potential_F_upper_reduction=max(0,p['F'][1]-f0[1]),source_conflicts=x.get('conflicts',[]),
                exact_observation_rows=o.get('exact_rows',[]),variant_observation_rows=o.get('variant_rows',[]),
                evidence_sha256=hashlib.sha256(ev.encode()).hexdigest())
            unknown.append(d);buckets[s][impact]+=1;obs_states[str(o.get('state'))]+=1
            for z in x.get('proofs',[]):
                proof_kinds[str(z.get('scope') or z.get('kind') or z.get('state'))]+=1
            if d['exact_observation_rows'] or d['variant_observation_rows']:
                positive.append(d)
        unknown.sort(key=lambda z:(not z['active_binding'],-z['potential_F_upper_reduction'],z['language'],z['source'],z['lexeme']))
        all_count=sum(map(len,source_rows.values()))
        finite=all_count-len(unknown)
        points=db.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        summary=dict(checkpoint='D253',source_pairs=all_count,finite_source_intervals=finite,unknown_source_uppers=len(unknown),source_points=points,
            active_unknown_pairs=sum(z['active_binding'] for z in unknown),unbound_unknown_pairs=sum(not z['active_binding'] for z in unknown),
            unknown_by_language=dict(C.Counter(z['language'] for z in unknown)),unknown_by_source={s:dict(v) for s,v in sorted(buckets.items())},
            observation_states=dict(obs_states),retained_proof_kinds=dict(proof_kinds),positive_observation_pairs=len(positive),
            positive_observation_active=sum(z['active_binding'] for z in positive),rank_status=rank_status,errors=dict(errors),error_examples=dict(sample),
            production_changed=False,global_certified=False,complete=False,source_writes=0,physical_sha256=sha(base),logical_sha256=PARENT)
        (out/'residual-queue.json').write_text(J(unknown)+'\n')
        (out/'positive-observation-queue.json').write_text(J(positive)+'\n')
        (out/'summary.json').write_text(J(summary)+'\n')
        print('D254_SUMMARY',J(summary),flush=True)
        print('D254_POSITIVE',J([{k:z[k] for k in ('lexeme','source','word','impact','observation_state','exact_observation_rows','variant_observation_rows')} for z in positive])[:30000],flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
