#!/usr/bin/env python3
"""Transactional owner-authorized post-root model partition; no admission/IPM changes."""
import argparse,collections,copy,hashlib,json,math,re,sqlite3,sys
from pathlib import Path
KEY='strict_representative_within_documented_and_recorded_residual_pool'
RANK=('stage643_model_rank','stage643_working_rank')
LEDGER='stage643_owner_postroot_batch_model_split'
ROUTES='stage643_owner_postroot_batch_scope_route'
PIN='598eccf7cb26c3b3e49f79b41dcbed0bbdc8fe196167c9e094f5c5889d3c7e58'
SCHEMA='stage643-owner-corrected-active-route-v1'
SUPER='stage643_owner_postroot_scope_route_supersessions'
EXACT={
 'et11:membership:3463':('et11:membership:3462','stage643:model:da:ru:documented-postroot:traditio','stage643:model:da:ru:documented-postroot:extradition','ru',159),
 'stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950':
   ('et11:membership:3406','stage643:model:da:en:latin-pivot:traditio','stage643:model:da:en:french-pivot:extradition','en',151),
}
V2_LEDGER=LEDGER+'_history'
V2_ROUTES=ROUTES+'_history'
REVISIONS='stage643_owner_postroot_batch_revisions'
V124_LEDGER='stage643_owner_postroot_model_split'
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def one(c,q,a=()):
 r=c.execute(q,a).fetchall();require(len(r)==1,f'wrong row multiplicity: {q}; {a!r}');return r[0]
def interval(f):
 return isinstance(f,list) and len(f)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in f) and 0<=f[0]<=f[1]<=100
def digest_ok(s):return isinstance(s,str) and re.fullmatch('[a-f0-9]{64}',s) is not None
def candidates(rows):
 groups=collections.defaultdict(list)
 for r in rows:groups[r['lexeme']].append(r)
 out=[]
 for l,rr in sorted(groups.items()):
  f=rr[0]['F'];w=rr[0]['word']
  require(all(r['F']==f and r['word']==w for r in rr),f'lexeme inconsistent across admitted scopes: {l}')
  out.append(dict(lexeme=l,F=f,typed_frequency=all(r['typed'] for r in rr),word=w,
     scopes=sorted({r['scope'] for r in rr}),senses=sorted({r['sense'] for r in rr})))
 return out
def load_roster(c,old,family,lang):
 q='''select b.membership_id,m.sense_id,m.lexeme_id,m.family,m.language,m.payload,
 b.F_lower,b.F_upper,b.typed_frequency,l.word,l.F_lower,l.F_upper,l.language
 from binding b join membership m on m.id=b.membership_id
 join ipm_lexeme l on l.id=m.lexeme_id where b.model_id=? order by b.membership_id'''
 out={}
 for s,si,l,fam,lg,p,lo,hi,typed,w,llo,lhi,llg in c.execute(q,(old,)):
  require(s not in out and (fam,lg,llg)==(family,lang,lang) and [lo,hi]==[llo,lhi] and interval([lo,hi]) and typed in (0,1),f'admitted row drift: {s}')
  out[s]=dict(scope=s,sense=si,lexeme=l,word=w,F=[lo,hi],typed=bool(typed),membership_payload=p)
 require(out and len(out)==one(c,'select count(*) from binding where model_id=?',(old,))[0],f'broken roster: {old}')
 return out
def caps(rank,pool):
 q=[['external',s,u] for s,u in rank['open_external_competitors']]+[['internal',s,u] for s,u in rank['open_internal_competitors']]+[['prior:'+k,s,u] for k,s,u in rank['open_prior_competitors']]
 vals=pool['recorded_competitors']
 require(len(q)==len(vals),'old exact comparator count drift')
 for v,b in zip(q,vals):
  require(isinstance(b,list) and len(b)==4 and b[:3]==v and interval([b[3],b[2]]),'exact comparator ordering or cap drift')
 return vals
def classify_new(classify,r,existing=None):
 # Call pinned original classifier for interval leader status. Existing survivor comparator
 # effective caps are then reused by exact ordinal; do not aggregate caps over homographs.
 q=copy.deepcopy(r)
 for k in ('open_external_competitors','open_internal_competitors','open_prior_competitors'):q[k]=[]
 p=classify(q,{},{});require(not p['strict_recorded_representative'] and not p['global_certified'],'classification improperly certified topology change')
 rr=[] if existing is None else caps(r,existing)
 floor=max((x['F'][0] for x in r['documented_candidates']),default=0)
 p['recorded_competitors']=copy.deepcopy(rr);p['unbounded_or_overlapping_recorded_competitors']=[copy.deepcopy(v) for v in rr if v[-1]>=floor]
 return p
def shape_rank(classify,r,model,rr,survive,pp,branch,additional_rank=None):
 # Clean stale rank/certification fields explicitly. Children receive no old comparator metadata.
 keep=('open_external_competitors','open_internal_competitors','open_prior_competitors',
       'prior_frontier_original_competitors','prior_frontier_replay_proof_table')
 new={k:copy.deepcopy(r[k]) for k in keep if survive and k in r}
 for k in keep[:3]:new.setdefault(k,[])
 cs=candidates(rr)
 f=max(v['F'][0] for v in cs); possible=sorted(v['lexeme'] for v in cs if v['F'][1]>=f)
 win=possible[0] if len(possible)==1 else None
 # Preserve documented rank-row shape per lexical candidate while checking all frequencies
 # and identifying any explicit scope lists that require partitioning.
 oldc={v['lexeme']:v for v in (additional_rank or {}).get('documented_candidates',[])}
 oldc.update({v['lexeme']:v for v in r['documented_candidates']})
 arr=[]
 for v in cs:
  e=copy.deepcopy(oldc[v['lexeme']])
  e.update(F=v['F'],typed_frequency=v['typed_frequency'])
  for k in ('scopes','senses'):
   if k in e:e[k]=v[k]
  arr.append(e)
 new.update(model=model,family=r['family'],language=r['language'],documented_candidates=arr,
          documented_representative=win,possible_documented_representatives=possible,
          frequency_bounds=[f,max(v['F'][1] for v in cs)],new_or_changed_model_competitor_coverage_requires_recheck=True,
          coverage_complete=False,global_certified=False,captured_representative_with_previous_coverage=None,
          historical_strict_representative_before_recorded_pool_recheck=None,**{KEY:None})
 out=classify_new(classify,new,pp if survive else None)
 new['current_recorded_pool_status']=out['status']
 return new,out,cs
def table_exists(c,t):
 return c.execute("select 1 from sqlite_master where type='table' and name=?",(t,)).fetchone() is not None
def lineage(c):
 """Read V125 originals and append-only later events without modifying either."""
 old={};routes={};reserved=set()
 if table_exists(c,V124_LEDGER):
  for m,p in c.execute(f'select legacy_model,payload from {V124_LEDGER} order by legacy_model'):
   x=json.loads(p);reserved.add(m)
   old[m]=[dict(event_sha256=sha(p),survives=False,packet_sha256=x['proof_sha256'],revision=124)]
   for s,n in sorted(x['exact_scope_lookup'].items()):
    require(s not in routes,f'historical exact scope moved more than once: {s}')
    routes[s]=dict(old_model=m,new_model=n,route_sha256=sha(canon([sha(p),s,n])),revision=124)
    reserved.add(n)
 for tab in (LEDGER,V2_LEDGER):
  if not table_exists(c,tab):continue
  order='legacy_model' if tab==LEDGER else 'revision,legacy_model'
  for m,p in c.execute(f'select legacy_model,payload from {tab} order by {order}'):
   x=json.loads(p)
   old.setdefault(m,[]).append(dict(event_sha256=sha(p),survives=x['legacy_model_survives'],
      packet_sha256=x['packet_sha256'],revision=x.get('revision',125)))
   reserved.add(m)
 for tab in (ROUTES,V2_ROUTES):
  if not table_exists(c,tab):continue
  order='scope' if tab==ROUTES else 'revision,scope'
  for s,m,n,p in c.execute(f'select scope,legacy_model,child_model,payload from {tab} order by {order}'):
   require(s not in routes,f'historical exact scope moved more than once: {s}')
   routes[s]=dict(old_model=m,new_model=n,route_sha256=sha(p),revision=json.loads(p).get('revision',125))
   reserved.add(n)
 if table_exists(c,SUPER):
  apply_route_supersessions(c,routes,reserved)
 return old,routes,reserved
def apply_route_supersessions(c,routes,reserved):
 """Forward compatibility shim for future owner engines; preserve immutable prior route chain."""
 for rev,scope,source,target,prior_sha,p in c.execute(
     f'select revision,scope,old_model,new_model,prior_route_sha256,payload from {SUPER} order by revision,scope'):
  prior=routes.get(scope);event=json.loads(p)
  require(prior is not None and prior['revision']<rev and prior['new_model']==source and prior['route_sha256']==prior_sha,
     f'broken or reordered active supersession chain: {scope}')
  require(source!=target and event['prior_route']==prior and event['revision']==rev and event['scope']==scope and
     event['old_model']==source and event['new_model']==target and event['authority']=='explicit_owner_distinguishes_models',
     f'supersession witness drift: {scope}')
  routes[scope]=dict(old_model=source,new_model=target,route_sha256=sha(p),revision=rev,
    supersedes_route_sha256=prior_sha)
  reserved.add(target)
def audit_history(c):
 old,routes,_=lineage(c)
 for s,r in sorted(routes.items()):
  parent,=one(c,'select model_id from binding where membership_id=?',(s,))
  require(parent==r['new_model'],f'predecessor owner route was remerged or rerouted: {s}')
  p,=one(c,'select payload from membership where id=?',(s,))
  require(json.loads(p).get('documented_model')==parent,f'owner model/written scope mismatch: {s}')
 for m,events in sorted(old.items()):
  if not events[-1]['survives']:
   require(not c.execute('select 1 from model where id=?',(m,)).fetchone(),f'archived legacy owner model resurrected: {m}')
 return dict(historical_old_models=len(old),historical_model_events=sum(map(len,old.values())),
    historical_exact_routes=len(routes),owner_lineage_sha256=sha(canon(dict(old=old,routes=routes))))
def model_output(n,fam,lang,prior_model,rranks):
  rc,q0,cs=rranks[RANK[0]]
  backup=json.loads(prior_model)
  doc=rc['documented_representative'];ds=next((v['scopes'][0] for v in cs if v['lexeme']==doc and len(v['scopes'])==1),None)
  backup.update(model=n,family=fam,language=lang,status='coverage_recheck_required_after_owner_model_split',
    first_postroot_formative=backup.get('first_postroot_formative'),
    shared_prefix_not_a_model_merge_key=True,frontier_replay_required=True,
    candidates=[dict(F=v['F'],exact_lexeme_frequency=v['typed_frequency'],lexeme=v['lexeme'],scopes=v['scopes'],senses=v['senses'],word=v['word']) for v in cs],
    proof=dict(archived_scopes_retained=sorted(v['lexeme'] for v in cs),possible_lexemes=rc['possible_documented_representatives'],
     open_competitors=copy.deepcopy(q0['recorded_competitors']),representative_lexeme=doc,representative_scope=ds,
     reason='documented_only_repartitioned_model_inventory_pending'),
    working_representative=None,conditional_representative=None,global_representative_certified=False,
    unassigned_intake_competitors=backup.get('unassigned_intake_competitors',[]),coverage_complete=False,
    new_or_changed_model_competitor_coverage_requires_recheck=True)
  for k in ('strict_recorded_representative',KEY,'captured_representative_with_previous_coverage','global_certified'):
   if k in backup:backup[k]=False if k=='global_certified' else None
  return backup,rranks
def execute(c,packet,lane,pin,classify,revision=162):
 require(type(revision) is int and revision>125,'nonincreasing revision id')
 require(packet.get('schema')==SCHEMA and isinstance(packet.get('lanes'),dict) and set(packet['lanes'])=={'less','cond'},'invalid packet schema')
 jobs=packet['lanes'][lane];require(isinstance(jobs,list) and 1<=len(jobs)<=2,'require one or two expressly authorized disjoint scopes per lane')
 grouped=collections.defaultdict(list);children=collections.defaultdict(set);seen=set()
 for x in jobs:
  for k in ('scope','lexeme','sense','word','language','old_model','new_model','branch'):
   require(isinstance(x.get(k),str) and bool(x[k].strip()),f'invalid {k}')
  require(digest_ok(x.get('proof_sha256')) and interval(x.get('expected_F')),'evidence or F lock missing')
  for k in ('expected_membership_sha256',):
   require(digest_ok(x.get(k)),f'missing exact {k}')
  for side in ('old',):
   for field in ('rank','pool'):
    k=f'expected_{side}_{field}_sha256';n=x.get(k)
    require(isinstance(n,dict) and set(n)==set(RANK) and all(map(digest_ok,n.values())),f'missing exact paired {k}')
  require(x.get('same_first_formative_documented') is True and digest_ok(x.get('previous_active_route_sha256')),'source and prior route checksum required')
  require('expected_typed_frequency' not in x or type(x['expected_typed_frequency']) is bool,'invalid typed lock')
  old,new,s=x['old_model'],x['new_model'],x['scope']
  require(s in EXACT and (old,new,x['language'])==EXACT[s][1:4],'scope not covered by explicit owner distinction')
  require(s not in seen and old!=new,'duplicate scope or self route')
  children[new].add(old)
  seen.add(s);grouped[old].append(x)
 require(not set(grouped)&set(children),'transitive partition within one batch not supported')
 if not jobs:return dict(lane=lane,revision=revision,binding_changes=0,model_changes=dict(added=0,archived=0,survived=0),frequency_changes=0,strict_certifications=0,**audit_history(c))
 require(not c.in_transaction,'caller already has transaction')
 c.execute('begin immediate')
 try:
  previous,routes,reserved=lineage(c)
  before_audit=audit_history(c)
  if table_exists(c,REVISIONS):
   last,=one(c,f'select max(revision) from {REVISIONS}')
   require(last is None or revision>last,'nonincreasing revision id')
  priors={};preserved_rows={}
  for job in jobs:
   s=job['scope'];peer_scope,_,_,_,rev=EXACT[s]
   prior=routes.get(s);peer=routes.get(peer_scope)
   require(prior is not None and prior['revision']==rev and prior['new_model']==job['old_model'] and
     prior['route_sha256']==job['previous_active_route_sha256'],'prior owner route is not the exact earlier active route')
   require(peer is None or peer['new_model']==job['old_model'],'traditional peer is not on the same live old route')
   priors[s]=prior
   for hold in (s,peer_scope):
    r=c.execute(f'select payload from {V2_ROUTES} where scope=?',(hold,)).fetchall()
    require(len(r)<=1 and (hold!=s or len(r)==1),'original append-only owner event missing')
    if r:preserved_rows[hold]=r[0][0]
  require(not set(children)&reserved,'cannot reuse any existing or retired owner model identity')
  for n in sorted(children):
   for t,k in [('model','id')]+[(t,'model')for t in (*RANK,'stage643_current_recorded_pool')]:
    require(not c.execute(f'select 1 from {t} where {k}=?',(n,)).fetchone(),f'new target collision: {n}')
   require(not c.execute('select 1 from suspended_experimental_binding where model_id=?',(n,)).fetchone(),f'new target already has protected scopes: {n}')
  require(all(previous[m][-1]['survives'] for m in set(grouped)&set(previous)),'cannot reuse archived model identity')
  plans={}
  def witnesses(m, fam, lang, rows, jobs, side):
   cs={v['lexeme']:v for v in candidates(rows.values())};out={}
   for t in RANK:
    a=one(c,f'select payload from {t} where model=?',(m,))[0]
    b=one(c,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t))[0]
    r,q=json.loads(a),json.loads(b)
    require(all(j.get('model')==m and j.get('family')==fam and j.get('language')==lang for j in (r,q)),f'rank identity drift: {m}/{t}')
    for x in jobs:
     for field,blob in [('rank',a),('pool',b)]:
      require(x[f'expected_{side}_{field}_sha256'][t]==sha(blob),f'{side} {field} checksum mismatch: {m}/{t}')
    rc={v['lexeme']:v for v in r['documented_candidates']}
    require(len(rc)==len(r['documented_candidates']) and set(rc)==set(cs),f'rank admitted roster mismatch: {m}/{t}')
    require(all(v['F']==cs[l]['F'] and v.get('typed_frequency',cs[l]['typed_frequency'])==cs[l]['typed_frequency'] for l,v in rc.items()),f'rank frequency mirror drift: {m}/{t}')
    require(not q.get('global_certified') and not r.get('global_certified'),f'global certificate needs explicit revocation: {m}')
    caps(r,q);out[t]=(a,b,r,q)
   return out
  for old,xs in sorted(grouped.items()):
   fam,lang,p=one(c,'select family,language,payload from model where id=?',(old,))
   old_suspended=c.execute('select scope from suspended_experimental_binding where model_id=? order by scope',(old,)).fetchall()
   raw=load_roster(c,old,fam,lang)
   split=collections.defaultdict(list);moves={}
   for x in sorted(xs,key=lambda z:z['scope']):
    s=x['scope'];r=raw.get(s)
    require(r is not None and x['language']==lang and all(r[k]==x[k] for k in ('lexeme','sense','word')) and r['F']==x['expected_F'],f'exact route drift: {s}')
    require(x.get('expected_membership_sha256',sha(r['membership_payload']))==sha(r['membership_payload']) and x.get('expected_typed_frequency',r['typed'])==r['typed'],f'optional row lock drift: {s}')
    require(not c.execute('select 1 from suspended_experimental_binding where scope=?',(s,)).fetchone(),f'suspended exact scope cannot transfer: {s}')
    require(json.loads(r['membership_payload']).get('documented_model') in (None,old),f'old documented payload model drift: {s}')
    split[x['new_model']].append(r);moves[s]=x
   survivors=[r for s,r in raw.items() if s not in moves]
   require(all(EXACT[x['scope']][0] in {r['scope'] for r in survivors} for x in xs),'traditional peer cannot be removed or reclassified')
   if survivors:split[old]=survivors
   pri=witnesses(old,fam,lang,raw,xs,'old')
   survivor_result=None
   if survivors:
    rranks={t:shape_rank(classify,r,old,survivors,True,q,None) for t,(_,_,r,q) in pri.items()}
    survivor_result=model_output(old,fam,lang,p,rranks)
   plans[old]=(fam,lang,p,raw,moves,pri,old_suspended,survivor_result)
  aggregate={}
  for n,sources in sorted(children.items()):
   source_ids=sorted(sources);first=plans[source_ids[0]]
   fam,lang=first[:2];merged={};per_mirror={k:[] for k in RANK};old_child_forms=set()
   for old in source_ids:
    of,ol,_,rows,moves,pri,_,_=plans[old]
    require((of,ol)==(fam,lang),f'cross-family/language target {n}')
    for sc,g in sorted(moves.items()):
     if g['new_model']!=n:continue
     require(sc not in merged,'duplicate scope while assembling shared target')
     merged[sc]=rows[sc];old_child_forms.add(g['branch'])
    for k in RANK:
     per_mirror[k].extend(pri[k][2]['documented_candidates'])
   require(len(old_child_forms)==1,f'competing post-root formative labels across old parents: {n}')
   branch=next(iter(old_child_forms))
   combined={k:shape_rank(classify,dict(model=n,family=fam,language=lang,documented_candidates=[]),n,
                merged.values(),False,None,branch,dict(documented_candidates=per_mirror[k])) for k in RANK}
   base=canon(dict(historical_superseded_models=source_ids,first_postroot_formative=branch,
                   newly_created_shared_formative_no_old_competitors_inherited=True))
   aggregate[n]=(fam,lang,merged,model_output(n,fam,lang,base,combined))
  def update_model(n,np,rr):
   require(c.execute('update model set payload=? where id=?',(canon(np),n)).rowcount==1,'existing model disappeared')
   for t,(r,q,_) in rr.items():
    require(c.execute(f'update {t} set payload=? where model=?',(canon(r),n)).rowcount==1,'existing rank mirror disappeared')
    require(c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(q),t,n)).rowcount==1,'existing comparator mirror disappeared')
  c.execute(f'create table if not exists {V2_LEDGER}(revision integer,legacy_model text,payload text not null,primary key(revision,legacy_model)) without rowid')
  c.execute(f'create table if not exists {V2_ROUTES}(revision integer,scope text unique,legacy_model text not null,child_model text not null,payload text not null,primary key(revision,scope)) without rowid')
  c.execute(f'create table if not exists {REVISIONS}(revision integer primary key,payload text not null) without rowid')
  c.execute(f'create table if not exists {SUPER}(revision integer,scope text,old_model text not null,new_model text not null,prior_route_sha256 text not null,payload text not null,primary key(revision,scope)) without rowid')
  # Create targets once before moving bindings so foreign keys are never suspended.
  for n,(fam,lang,merged,(np,rr)) in sorted(aggregate.items()):
   c.execute('insert into model(id,family,language,payload) values (?,?,?,?)',(n,fam,lang,canon(np)))
   for t,(r,q,_) in rr.items():
    c.execute(f'insert into {t}(model,payload) values (?,?)',(n,canon(r)))
    c.execute('insert into stage643_current_recorded_pool(rank_table,model,payload) values (?,?,?)',(t,n,canon(q)))
  for old,(fam,lang,p,raw,moves,pri,old_suspended,survivor_result) in sorted(plans.items()):
   routing={s:moves[s]['new_model'] if s in moves else old for s in sorted(raw)}
   survivor=survivor_result is not None
   ledger=dict(lane=lane,revision=revision,predecessor_owner_events=previous.get(old,[]),authority='user_direct_correction',packet_sha256=pin,original_model=p,
     original_rank={t:[a,b] for t,(a,b,_,_) in pri.items()},original_membership_payloads={s:r['membership_payload'] for s,r in raw.items()},
     original_admitted_binding_locks={s:{k:v for k,v in r.items() if k!='membership_payload'} for s,r in raw.items()},
     exact_scope_routing=routing,exact_owner_rows=moves,legacy_model_survives=survivor,archived_original_competitors_require_scope_routing=not survivor,
     suspended_scope_locks_kept_on_legacy=[s for s, in old_suspended],
     comparator_arrays_copied_to_children=False,strict_or_global_certification_preserved=False,
     new_shared_child_source_models={n:sorted(children[n]) for n in sorted({x['new_model'] for x in moves.values()})},
     no_historical_membership_or_frequency_mutation=True)
   c.execute(f'insert into {V2_LEDGER} values (?,?,?)',(revision,old,canon(ledger)))
   if survivor:update_model(old,*survivor_result)
   for s,x in sorted(moves.items()):
    n=x['new_model'];b=json.loads(raw[s]['membership_payload'])
    b.update(documented_model=n,prior_model_superseded_by_owner=old,first_postroot_formative=x['branch'],
       owner_model_split_proof_sha256=x['proof_sha256'])
    require(c.execute('update binding set model_id=? where model_id=? and membership_id=?',(n,old,s)).rowcount==1,'scoped binding update drift')
    require(c.execute('update membership set payload=? where id=?',(canon(b),s)).rowcount==1,'scoped payload update drift')
    prior=priors[s]
    c.execute(f'insert into {SUPER} values (?,?,?,?,?,?)',(revision,s,old,n,prior['route_sha256'],
       canon(dict(lane=lane,revision=revision,scope=s,old_model=old,new_model=n,packet_sha256=pin,
       authority='explicit_owner_distinguishes_models',exact_owner_row=x,prior_route=prior,
       prior_owner_route_payload=preserved_rows[s],original_membership_payload=raw[s]['membership_payload']))))
   if not survivor:
    for t in RANK:c.execute(f'delete from {t} where model=?',(old,))
    c.execute('delete from stage643_current_recorded_pool where model=?',(old,))
    require(c.execute('delete from model where id=?',(old,)).rowcount==1,'vacated parent disappeared')
   require(c.execute('select scope from suspended_experimental_binding where model_id=? order by scope',(old,)).fetchall()==old_suspended,'protected suspended scope changed')
   if survivor:
    after=load_roster(c,old,fam,lang)
    exact={s:r for s,r in raw.items() if s not in moves}
    require(after==exact,'unmoved old admitted scope changed')
  for n,(fam,lang,merged,(_,rr)) in sorted(aggregate.items()):
   require(not c.execute('select 1 from suspended_experimental_binding where model_id=?',(n,)).fetchone(),'target acquired protected scope')
   after=load_roster(c,n,fam,lang)
   require(set(after)==set(merged),'postflight shared target lost or gained scope')
   for sc,r in after.items():
    before=merged[sc]
    require(all(r[k]==before[k] for k in ('word','F','typed','lexeme','sense')),'postflight scope changed unexpectedly')
   for t,(r,q,_) in rr.items():
    require(not q['recorded_competitors'] and all(not r[k] for k in ('open_external_competitors','open_internal_competitors','open_prior_competitors')) and
           not q['global_certified'] and not q['strict_recorded_representative'],'new shared child inherited prior comparator/certification')
  require(all(one(c,f'select payload from {V2_ROUTES} where scope=?',(s,))[0]==b for s,b in preserved_rows.items()),
          'immutable V145 original owner route payloads changed')
  after_audit=audit_history(c)
  require(after_audit['historical_exact_routes']==before_audit['historical_exact_routes'] and
     after_audit['historical_model_events']==before_audit['historical_model_events']+len(plans),'incomplete cumulative owner lineage')
  c.execute(f'insert into {REVISIONS} values (?,?)',(revision,canon(dict(lane=lane,packet_sha256=pin,before=before_audit,after=after_audit))))
  require(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 except BaseException:
  c.rollback();raise
 alive=sum(z[-1] is not None for z in plans.values())
 c.commit()
 return dict(lane=lane,revision=revision,**after_audit,binding_changes=len(jobs),model_changes=dict(added=len(children),archived=len(grouped)-alive,survived=alive),frequency_changes=0,strict_certifications=0,prior_route_supersessions=len(jobs),packet_sha256=pin)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','packet','pinned-pos-dir'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--packet-sha256',required=True);p.add_argument('--lane',choices=('less','cond'),required=True)
 p.add_argument('--revision',type=int,required=True)
 a=p.parse_args();pb=a.packet.read_bytes()
 require(sha(pb)==a.packet_sha256,'owner split packet checksum mismatch')
 require(sha((a.pinned_pos_dir/'recorded_pool.py').read_bytes())==PIN,'pinned classifier drift')
 sys.path.insert(0,str(a.pinned_pos_dir));from recorded_pool import classify
 with sqlite3.connect(a.index.resolve().as_uri()+'?mode=rw',uri=True) as db:
  db.execute('pragma foreign_keys=on');print(canon(execute(db,json.loads(pb),a.lane,a.packet_sha256,classify,a.revision)))
