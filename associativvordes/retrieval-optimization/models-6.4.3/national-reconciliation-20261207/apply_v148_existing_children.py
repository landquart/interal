#!/usr/bin/env python3
"""Transactional owner-authorized post-root model partition; no admission/IPM changes."""
import argparse,collections,copy,hashlib,json,math,re,sqlite3,sys
from pathlib import Path
KEY='strict_representative_within_documented_and_recorded_residual_pool'
RANK=('stage643_model_rank','stage643_working_rank')
LEDGER='stage643_owner_postroot_batch_model_split'
ROUTES='stage643_owner_postroot_batch_scope_route'
PIN='598eccf7cb26c3b3e49f79b41dcbed0bbdc8fe196167c9e094f5c5889d3c7e58'
SCHEMA='stage643-owner-existing-child-v1'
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
 from apply_v147_owner_extradition_correction import apply_route_supersessions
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
 apply_route_supersessions(c,routes,reserved)
 return old,routes,reserved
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
def execute(c,packet,lane,pin,classify,revision=141):
 require(type(revision) is int and revision>125,'nonincreasing revision id')
 require(packet.get('schema')==SCHEMA and isinstance(packet.get('lanes'),dict) and set(packet['lanes'])=={'less','cond'},'invalid packet schema')
 jobs=packet['lanes'][lane];require(isinstance(jobs,list),'invalid lane rows')
 grouped=collections.defaultdict(list);children=collections.defaultdict(set);seen=set()
 for x in jobs:
  for k in ('scope','lexeme','sense','word','language','old_model','new_model','branch','target_anchor_scope','target_anchor_sense'):
   require(isinstance(x.get(k),str) and bool(x[k].strip()),f'invalid {k}')
  require(digest_ok(x.get('proof_sha256')) and interval(x.get('expected_F')),'evidence or F lock missing')
  for k in ('expected_membership_sha256','target_anchor_membership_sha256'):
   require(digest_ok(x.get(k)),f'missing exact {k}')
  for side in ('old','target'):
   for field in ('rank','pool'):
    k=f'expected_{side}_{field}_sha256';n=x.get(k)
    require(isinstance(n,dict) and set(n)==set(RANK) and all(map(digest_ok,n.values())),f'missing exact paired {k}')
  require(x.get('same_first_formative_documented') is True,'independent exact same-formative evidence required')
  require('expected_typed_frequency' not in x or type(x['expected_typed_frequency']) is bool,'invalid typed lock')
  old,new,s=x['old_model'],x['new_model'],x['scope']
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
  require(not seen&set(routes),'scope already owner-routed; existing-child integration or rerouting is on hold')
  require(all(previous[m][-1]['survives'] for m in set(children)&set(previous)),'cannot revive retired target model')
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
   require(survivors or not old_suspended,f'vacated model retains protected suspended bindings: {old}')
   if survivors:split[old]=survivors
   pri=witnesses(old,fam,lang,raw,xs,'old')
   newrows={}; targets={}; full=dict(raw)
   for n,moved in sorted(split.items()):
    survive=n==old
    if survive:
     branch=None;rs=moved;nr=pri;prior_model=p
    else:
     brs=sorted({moves[z['scope']]['branch'] for z in moved})
     require(len(brs)==1,f'competing branch labels for one target: {n}');branch=brs[0]
     f2,l2,prior_model=one(c,'select family,language,payload from model where id=?',(n,))
     require((f2,l2)==(fam,lang),f'cross-family/language target {n}')
     prewoven=load_roster(c,n,fam,lang)
     require(not prewoven.keys()&full.keys(),'scope already in target pool')
     target_suspended=c.execute('select scope from suspended_experimental_binding where model_id=? order by scope',(n,)).fetchall()
     target_jobs=[moves[z['scope']] for z in moved]
     for g in target_jobs:
      aid=g['target_anchor_scope'];ar=prewoven.get(aid)
      require(ar is not None and ar['sense']==g['target_anchor_sense'] and sha(ar['membership_payload'])==g['target_anchor_membership_sha256'] and
        json.loads(ar['membership_payload']).get('documented_model')==n and
        not c.execute('select 1 from suspended_experimental_binding where scope=?',(aid,)).fetchone(),f'active same-formative child anchor drift: {aid}')
     nr=witnesses(n,fam,lang,prewoven,target_jobs,'target')
     targets[n]=(target_suspended,prewoven,prior_model,nr)
     full.update(prewoven)
     continue  # Rank and write the target only once, on the full cross-parent roster.
    rranks={t:shape_rank(classify,r,n,rs,True,q,branch) for t,(_,_,r,q) in nr.items()}
    newrows[n]=model_output(n,fam,lang,prior_model,rranks)
   plans[old]=(fam,lang,p,raw,moves,pri,old_suspended,targets,full,newrows)
  aggregate={}
  for n,sources in sorted(children.items()):
   source_ids=sorted(sources);first=plans[source_ids[0]]
   fam,lang=first[:2]
   t=first[7][n];held,prior_members,prior_model,nr=t
   merged=dict(prior_members);per_mirror={k:[] for k in RANK}
   old_child_forms=set();anchors=set()
   for old in source_ids:
    of,ol,_,rows,moves,pri,_,tt,_,_=plans[old]
    require((of,ol)==(fam,lang) and tt[n]==t,f'inconsistent target preimages for {n} from {old}')
    for sc,g in sorted(moves.items()):
     if g['new_model']!=n:continue
     require(sc not in merged,'duplicate scope while assembling shared target')
     merged[sc]=rows[sc];old_child_forms.add(g['branch'])
     anchors.add((g['target_anchor_scope'],g['target_anchor_sense'],g['target_anchor_membership_sha256']))
    for k in RANK:
     per_mirror[k].extend(pri[k][2]['documented_candidates'])
   require(len(anchors)==1,f'competing exact live target anchors: {n}')
   require(len(old_child_forms)==1,f'competing post-root formative labels across old parents: {n}')
   branch=next(iter(old_child_forms))
   combined={k:shape_rank(classify,r,n,merged.values(),True,q,branch,dict(documented_candidates=per_mirror[k]))
        for k,(_,_,r,q) in nr.items()}
   aggregate[n]=(fam,lang,held,prior_members,merged,model_output(n,fam,lang,prior_model,combined))
  def update_model(n,np,rr):
   require(c.execute('update model set payload=? where id=?',(canon(np),n)).rowcount==1,'existing model disappeared')
   for t,(r,q,_) in rr.items():
    require(c.execute(f'update {t} set payload=? where model=?',(canon(r),n)).rowcount==1,'existing rank mirror disappeared')
    require(c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(q),t,n)).rowcount==1,'existing comparator mirror disappeared')
  c.execute(f'create table if not exists {V2_LEDGER}(revision integer,legacy_model text,payload text not null,primary key(revision,legacy_model)) without rowid')
  c.execute(f'create table if not exists {V2_ROUTES}(revision integer,scope text unique,legacy_model text not null,child_model text not null,payload text not null,primary key(revision,scope)) without rowid')
  c.execute(f'create table if not exists {REVISIONS}(revision integer primary key,payload text not null) without rowid')
  for old,(fam,lang,p,raw,moves,pri,old_suspended,targets,full,newrows) in sorted(plans.items()):
   routing={s:moves[s]['new_model'] if s in moves else old for s in sorted(raw)}
   survivor=old in newrows
   routing_with_targets=dict(routing)
   for n,(_,tt,_,_) in targets.items():routing_with_targets.update({s:n for s in tt})
   ledger=dict(lane=lane,revision=revision,predecessor_owner_events=previous.get(old,[]),authority='user_direct_correction',packet_sha256=pin,original_model=p,
     original_rank={t:[a,b] for t,(a,b,_,_) in pri.items()},original_membership_payloads={s:r['membership_payload'] for s,r in raw.items()},
     original_admitted_binding_locks={s:{k:v for k,v in r.items() if k!='membership_payload'} for s,r in raw.items()},
     exact_scope_routing=routing,exact_owner_rows=moves,legacy_model_survives=survivor,archived_original_competitors_require_scope_routing=not survivor,
     suspended_scope_locks_kept_on_legacy=[s for s, in old_suspended],
     comparator_arrays_copied_to_children=False,strict_or_global_certification_preserved=False,
     continuing_into_existing_children=True,existing_child_preimages={n:dict(original_model=mp,
      original_rank={t:[a,b] for t,(a,b,_,_) in nr.items()},original_membership_payloads={s:r['membership_payload'] for s,r in tt.items()},
      original_admitted_binding_locks={s:{k:v for k,v in r.items() if k!='membership_payload'} for s,r in tt.items()},
      stable_suspended_scopes=[s for s, in ts]) for n,(ts,tt,mp,nr) in targets.items()},
     no_historical_membership_or_frequency_mutation=True)
   c.execute(f'insert into {V2_LEDGER} values (?,?,?)',(revision,old,canon(ledger)))
   if survivor:update_model(old,*newrows[old])
   for s,x in sorted(moves.items()):
    n=x['new_model'];b=json.loads(raw[s]['membership_payload'])
    b.update(documented_model=n,prior_model_superseded_by_owner=old,first_postroot_formative=x['branch'],
       owner_model_split_proof_sha256=x['proof_sha256'])
    require(c.execute('update binding set model_id=? where model_id=? and membership_id=?',(n,old,s)).rowcount==1,'scoped binding update drift')
    require(c.execute('update membership set payload=? where id=?',(canon(b),s)).rowcount==1,'scoped payload update drift')
    c.execute(f'insert into {V2_ROUTES} values (?,?,?,?,?)',(revision,s,old,n,canon(dict(lane=lane,revision=revision,packet_sha256=pin,exact_owner_row=x,original_membership_payload=raw[s]['membership_payload']))))
   if not survivor:
    for t in RANK:c.execute(f'delete from {t} where model=?',(old,))
    c.execute('delete from stage643_current_recorded_pool where model=?',(old,))
    require(c.execute('delete from model where id=?',(old,)).rowcount==1,'vacated parent disappeared')
   require(c.execute('select scope from suspended_experimental_binding where model_id=? order by scope',(old,)).fetchall()==old_suspended,'protected suspended scope changed')
   if survivor:
    after=load_roster(c,old,fam,lang)
    exact={s:r for s,r in raw.items() if s not in moves}
    require(after==exact,'unmoved old admitted scope changed')
  for n,(fam,lang,held,prior_members,merged,result) in sorted(aggregate.items()):
   update_model(n,*result)
   require(c.execute('select scope from suspended_experimental_binding where model_id=? order by scope',(n,)).fetchall()==held,'protected target scope changed')
   after=load_roster(c,n,fam,lang)
   require(set(after)==set(merged),'postflight shared target lost or gained scope')
   for sc,r in after.items():
    before=merged[sc]
    require(all(r[k]==before[k] for k in ('word','F','typed','lexeme','sense')),'postflight scope changed unexpectedly')
    if sc in prior_members:require(r['membership_payload']==before['membership_payload'],'stable child membership bytes changed')
  after_audit=audit_history(c)
  require(after_audit['historical_exact_routes']==before_audit['historical_exact_routes']+len(jobs) and
     after_audit['historical_model_events']==before_audit['historical_model_events']+len(plans),'incomplete cumulative owner lineage')
  c.execute(f'insert into {REVISIONS} values (?,?)',(revision,canon(dict(lane=lane,packet_sha256=pin,before=before_audit,after=after_audit))))
  require(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 except BaseException:
  c.rollback();raise
 c.commit()
 alive=sum(o in z[-1] for o,z in plans.items())
 return dict(lane=lane,revision=revision,**after_audit,binding_changes=len(jobs),model_changes=dict(added=0,archived=len(grouped)-alive,survived=alive,touched_existing_children=len(children)),frequency_changes=0,strict_certifications=0,packet_sha256=pin)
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
