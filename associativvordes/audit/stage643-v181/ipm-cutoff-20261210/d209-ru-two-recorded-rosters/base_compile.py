#!/usr/bin/env python3
"""Replay two explicitly enumerated recorded-cohort proofs, without SQLite writes."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
BASE='stage643_owner_postroot_batch_model_split'
HIST=BASE+'_history'
EDGE='stage643_owner_postroot_batch_scope_route'
SUPER='stage643_owner_postroot_scope_route_supersessions'
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
LOCK='64c1be8c1b1ff9d16601ca86420d49f3b011c8f54a22f42ddadecb2ca33e6f3c'
HOLD=('stage643_v181_reconciled_census','residual','direct_model_review','direct_preferred_model',
      'stage643_v181_exact_donor_and_scope_proofs','stage643_v181_comparison_routes')
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def ck(v,s):
    if not v:raise ValueError(s)
def q(c,sql,args=()):return c.execute(sql,args).fetchall()
def cell(c,t,where,args):
    r=q(c,f'SELECT payload FROM {t} WHERE {where}',args);ck(len(r)==1,f'exact_row_missing_or_ambiguous:{t}')
    return r[0][0]
def ro(f):return sqlite3.connect(Path(f).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def stable_open_rank(r,p):
    return not any(r[k] for k in ('open_internal_competitors','open_external_competitors','open_prior_competitors')) and not any(p[k] for k in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors'))
def validate_archive(c,old,cfg,ident,d):
    cohort={v[0] for v in ident.values()}
    for rt in T:
        ar={}
        for t in A:
            raw=cell(c,t,'rank_table=? AND model=?',(rt,old))
            ck(h(raw)==cfg['archive_sha256'][rt][t],'archive_payload_drift')
            j=ar[t]=json.loads(raw)
            ck(j["model"]==old and j["rank_table"]==rt and not j["global_certified"] and
               j["recorded_competitors"]==[] and not j.get("recorded_competitor_blockers") and
               not j.get("unbounded_or_overlapping_recorded_competitors"),'archive_not_explicitly_empty')
            ck(set(j['possible_documented_representatives'])<=cohort and
               {x['lexeme'] for x in j.get('unresolved_documented_source_intervals',[])}<=cohort,'unknown_archived_cohort')
        ck({x['lexeme'] for x in ar[A[0]]['documented_candidates']}==cohort and len(ar[A[0]]['documented_candidates'])==len(cohort),'original_archive_binding_roster')
        r,p=map(json.loads,d['original_rank'][rt])
        ck(r['model']==p['model']==old and stable_open_rank(r,p) and
           {x['lexeme'] for x in r['documented_candidates']}==cohort and len(r['documented_candidates'])==len(cohort),'original_event_rank_coverage')
def event(c,old,cfg):
    b=q(c,f'SELECT payload FROM {BASE} WHERE legacy_model=?',(old,))
    v=q(c,f'SELECT revision,payload FROM {HIST} WHERE legacy_model=? ORDER BY revision',(old,))
    want=cfg['event_base_sha256']
    ck((len(b)==1 and h(b[0][0])==want if want else not b) and
       {str(i):h(x) for i,x in v}==cfg['history_sha256'] and len(b)+len(v)==1,'owner_event_pin_or_history_roster')
    rev,raw=(None,b[0][0]) if b else v[0]
    d=json.loads(raw)
    route=d['exact_scope_routing'];lx=d['original_admitted_binding_locks']; orig=d['original_membership_payloads']; ex=d['exact_owner_rows']
    ck(d['authority']=='user_direct_correction' and route==cfg['original_routes'] and route.keys()==lx.keys()==orig.keys()
       and set(ex)=={s for s,m in route.items() if m!=old}
       and not d['comparator_arrays_copied_to_children'] and not d['suspended_scope_locks_kept_on_legacy']
       and d['no_historical_membership_or_frequency_mutation'] and not d['strict_or_global_certification_preserved']
       and d['legacy_model_survives']==(old in route.values())==cfg['survives']
       and d['archived_original_competitors_require_scope_routing']==(not cfg['survives']),'owner_scope_partition')
    ident={s:(x['lexeme'],x['sense'],x['word']) for s,x in lx.items()}
    for s,x in lx.items():
        j=json.loads(orig[s]);ck(x['scope']==j['scope']==s and (j['lexeme'],j['sense'],j['word'])==ident[s],'historical_lexical_identity')
    route_evidence={}
    for s,x in ex.items():
        m=route[s]
        if rev is None:
            r=cell(c,EDGE,'scope=? AND legacy_model=? AND child_model=?',(s,old,m))
        else:
            r=cell(c,EDGE+'_history','revision=? AND scope=? AND legacy_model=? AND child_model=?',(rev,s,old,m))
        j=json.loads(r)
        ck(j['exact_owner_row']==x and j['original_membership_payload']==orig[s] and j['packet_sha256']==d['packet_sha256']
           and j.get('revision')==rev and j['lane']==d['lane'] and
           (x['lexeme'],x['sense'],x['word'])==ident[s] and x['scope']==s and x['old_model']==old and x['new_model']==m,
           'owner_move_exact_route_payload')
        route_evidence[s]=r
    validate_archive(c,old,cfg,ident,d)
    return dict(route),ident,route_evidence
def supersede(c,cfg,route,ident,move):
    rosters=[]
    todo=cfg['supersessions']
    for s in route:
        observed=q(c,f'SELECT revision,old_model,new_model FROM {SUPER} WHERE scope=? ORDER BY revision',(s,))
        expect=[(e['revision'],e['from'],e['to']) for e in todo if e['scope']==s]
        ck(observed==expect,'unexpected_supersession')
    for e in todo:
        s,a,b,rev=e['scope'],e['from'],e['to'],e['revision']
        ck(route[s]==a and s in move,'superseded_scope_does_not_match_exact_move')
        got=q(c,f'SELECT prior_route_sha256,payload FROM {SUPER} WHERE revision=? AND scope=? AND old_model=? AND new_model=?',(rev,s,a,b))
        ck(len(got)==1 and h(got[0][1])==e['scope_sha256'] and got[0][0]==h(move[s]),'supersession_identity_pin')
        j=json.loads(got[0][1]); x=j['exact_owner_row']
        raw=cell(c,HIST,'legacy_model=? AND revision=?',(a,rev))
        d=json.loads(raw)
        ck(h(raw)==e['event_sha256'] and d['authority']=='user_direct_correction'
           and j['authority']=='explicit_owner_distinguishes_models'
           and j['prior_owner_route_payload']==move[s] and j['prior_route']['route_sha256']==h(move[s])
           and j['scope']==x['scope']==s and j['old_model']==x['old_model']==a and j['new_model']==x['new_model']==b
           and d['packet_sha256']==j['packet_sha256'] and d['exact_owner_rows']=={s:x}
           and d['exact_scope_routing']=={k:(b if k==s else a) for k,v in route.items() if v==a}
           and d['legacy_model_survives'] and not d['comparator_arrays_copied_to_children']
           and not d['suspended_scope_locks_kept_on_legacy'] and d['no_historical_membership_or_frequency_mutation']
           and (x['lexeme'],x['sense'],x['word'])==ident[s],'supersession_owner_and_retained_scope_gate')
        ck({k:(v['lexeme'],v['sense'],v['word']) for k,v in d['original_admitted_binding_locks'].items()}
           =={k:ident[k] for k,v in route.items() if v==a},'supersession_complete_pre_move_roster')
        ck(d['original_membership_payloads'][s]==j['original_membership_payload'],'supersession_prior_membership_payload_changed')
        for rt in T:
            r,p=map(json.loads,d['original_rank'][rt]);ck(stable_open_rank(r,p) and r['model']==p['model']==a and
                {u['lexeme'] for u in r['documented_candidates']}=={ident[k][0] for k,v in route.items() if v==a},
                'supersession_snapshot_not_explicitly_closed')
        route[s]=b;rosters.append(e)
    return rosters
def route_current(c,old,cfg,route,ident):
    expect={}
    for s,m in route.items():
        actual=q(c,"""SELECT b.model_id,m.lexeme_id,m.sense_id,i.word,m.language,b.F_lower,b.F_upper,b.typed_frequency
                      FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity i ON i.id=m.lexeme_id
                      WHERE b.membership_id=?""",(s,))
        ck(len(actual)==1 and actual[0][:5]==(m,*ident[s],old.split(':')[3]),'current_exact_owner_binding_differs')
        expect[s]=actual[0][5:]
        ck(not q(c,'SELECT 1 FROM suspended_experimental_binding WHERE scope=?',(s,)),'owner_scope_suspended')
    exists=bool(q(c,'SELECT 1 FROM model WHERE id=?',(old,)))
    ck(exists==cfg['survives'],'predecessor_survival')
    ck(not q(c,'SELECT 1 FROM suspended_experimental_binding WHERE model_id=?',(old,)),'predecessor_suspended_scope')
    ck({x for x, in q(c,'SELECT membership_id FROM binding WHERE model_id=?',(old,))}=={s for s,m in route.items() if m==old},'retained_predecessor_live_scope')
    for rt in T:
        if not exists:
            ck(not q(c,f'SELECT 1 FROM {rt} WHERE model=?',(old,)) and
               not q(c,f'SELECT 1 FROM {POOL} WHERE rank_table=? AND model=?',(rt,old)),'retired_predecessor_reappeared')
        else:
            r=json.loads(cell(c,rt,'model=?',(old,)));p=json.loads(cell(c,POOL,'rank_table=? AND model=?',(rt,old)))
            ck(stable_open_rank(r,p) and {x['lexeme'] for x in r['documented_candidates']}=={ident[s][0] for s,m in route.items() if m==old},
               'retained_predecessor_open_or_scope_drift')
    if exists:
        for t in HOLD:ck(not q(c,f'SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1',('"'+old+'"',)),'retained_predecessor_has_held_scope')
    return expect
def model(c,m,old,w,route,ident,live,context):
    rs=[]
    for t in HOLD:
        ck(not q(c,f'SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1',('"'+m+'"',)),f'live_held_or_potential_scope:{t}')
    ck(not q(c,'SELECT 1 FROM suspended_experimental_binding WHERE model_id=?',(m,)),'child_suspended_scope')
    md=cell(c,'model','id=?',(m,));d=json.loads(md)
    ck(d['historical_superseded_model']==old and d['conditional_representative'] is None and
       d['unassigned_intake_competitors'] in ([], '[]') and d['proof']['open_competitors']==[], 'child_model_open_or_different')
    own={k for k,v in route.items() if v==m}
    ck(own and own=={s for s, in q(c,'SELECT membership_id FROM binding WHERE model_id=?',(m,))} and
       {(s,z['lexeme'],e,z['word']) for z in d['candidates'] for s,e in zip(z['scopes'],z['senses'],strict=True)}
         =={(s,*ident[s]) for s in own}, 'child_scope_roster_not_exact')
    ownlex={ident[s][0] for s in own}
    for rt in T:
        rr=cell(c,rt,'model=?',(m,));pp=cell(c,POOL,'rank_table=? AND model=?',(rt,m));r,p=json.loads(rr),json.loads(pp)
        ck(stable_open_rank(r,p) and r[FLAG] and r[STRICT] is None and p['status']=='coverage_recheck_required' and p['strict_recorded_representative'] is None
           and not r['global_certified'] and not p['global_certified'] and not r['coverage_complete'] and not p['coverage_complete'],'current_rank_or_pool_not_eligible')
        cands={z['lexeme']:(z['F'],z['typed_frequency']) for z in r['documented_candidates']}
        ck(set(cands)==ownlex and len(cands)==len(r['documented_candidates']) and len(ownlex)==len(own)
           and all(cands[ident[s][0]]==(list(live[s][:2]),bool(live[s][2])) for s in own),'rank_candidate_vs_binding_frequency')
        ck(all(math.isfinite(a) and math.isfinite(b) and 0<=a<=b<=100 for (a,b),_ in cands.values()),'invalid_interval')
        low,high=map(max,zip(*(v for v,_ in cands.values())))
        rivals={i:v[1] for i,(v,_) in cands.items() if i!=w}
        top=max(rivals.values(),default=0.)
        ck(w in cands and cands[w][0][0]==low and top<low and r['frequency_bounds']==[low,high]
           and r['documented_representative']==p['documented_representative']==w
           and r['possible_documented_representatives']==p['possible_documented_representatives']==[w]
           and p['representative_F_lower']==low, 'no_unique_strict_documented_margin')
        rs.append(dict(rank_table=rt,model=m,winner=w,F=[low,high],maximum_possible_F=top,documented_rival_upper=rivals,
            exact_scopes={s:list(ident[s]) for s in sorted(own)},model_payload_sha256=h(md),rank_payload_sha256=h(rr),
            current_recorded_pool_sha256=h(pp),**context))
    return rs
def compile(c,plans):
    out=[];skips={}
    wanted={x for p in plans for x in p['children']}
    origins={m:set() for m in wanted}
    for t in (BASE,HIST):
        for old,raw in q(c,f'SELECT legacy_model,payload FROM {t}'):
            for target in json.loads(raw)['exact_scope_routing'].values():
                if target in wanted and target!=old:origins[target].add(old)
    for cfg in plans:
        old=cfg['predecessor']
        try:
            rt,ids,moves=event(c,old,cfg)
            sup=supersede(c,cfg,rt,ids,moves)
            live=route_current(c,old,cfg,rt,ids)
        except (ValueError,KeyError) as e:
            skips.update({m:str(e) for m in cfg['children']});continue
        for m,w in cfg['children'].items():
            try:
                ck(origins[m]=={old} and not q(c,f'SELECT 1 FROM {A[0]} WHERE model=?',(m,)), 'multiple_origins_or_preexisting_child_archive')
                ctx=dict(predecessor=old,predecessor_retained=cfg['survives'],archive_pins=cfg['archive_sha256'],
                    owner_event_base_sha256=cfg['event_base_sha256'],owner_history_sha256=cfg['history_sha256'],
                    owner_move_hashes={s:h(p) for s,p in sorted(moves.items())},owner_supersessions=sup,
                    routed_out_scopes={s:{"destination":v,"identity":ids[s],"comparison":False} for s,v in sorted(rt.items()) if v!=m})
                out.extend(model(c,m,old,w,rt,ids,live,ctx))
            except (ValueError,KeyError) as e:skips[m]=str(e)
    return dict(models=out,skipped=skips,global_certified=False,scope="three pinned archived predecessor views, exhaustive exact owner moves and supersessions, exact live recorded child; not global inventory coverage")
if __name__=='__main__':
    pins=Path(__file__).with_name('scope-locks.json').read_text();ck(h(pins)==LOCK,'approved plan checksum')
    with ro(sys.argv[1]) as c:
        c.execute('PRAGMA query_only=ON')
        j=compile(c,json.loads(pins))
    s=json.dumps(j,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n'
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open('x') as out:out.write(s)
    else:print(s,end='')
