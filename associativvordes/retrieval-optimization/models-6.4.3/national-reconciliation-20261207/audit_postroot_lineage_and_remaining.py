#!/usr/bin/env python3
"""Independent inventory of exact prefixed scopes not yet source-adjudicated."""
import argparse,collections,gzip,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en':752,'de':543,'ru':400}
ONE='stage643_owner_postroot_model_split'
FIRST='stage643_owner_postroot_batch_model_split'
HISTORY=FIRST+'_history'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def export(path,out,lane):
 d=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 tables={x[0]for x in d.execute("select name from sqlite_schema where type='table'")}
 latest={};moves={};evt=collections.Counter();delta=collections.Counter()
 granted_new_children={};observed_new_child_parents={}
 correction_table='stage643_owner_postroot_scope_route_supersessions'
 supersessions={}
 applied_supersessions=set()
 if correction_table in tables:
  for rev,scope,old,new,prior,p0 in d.execute('select revision,scope,old_model,new_model,prior_route_sha256,payload from '+correction_table):
   event=json.loads(p0)
   require(event['lane']==lane and event['revision']==rev and event['scope']==scope and event['old_model']==old and event['new_model']==new and
     event['authority']=='explicit_owner_distinguishes_models','owner correction provenance does not identify exact current route')
   require(__import__('hashlib').sha256(event['prior_owner_route_payload'].encode()).hexdigest()==prior,'original exact prior owner bytes not reproduced')
   require(d.execute('select payload from stage643_owner_postroot_batch_scope_route_history where scope=?',(scope,)).fetchall()==
     [(event['prior_owner_route_payload'],)],'historical exact event not retained verbatim')
   require((rev,scope)not in supersessions,'duplicate exact later owner override')
   supersessions[rev,scope]=(old,new)
 for t in (ONE,FIRST,HISTORY):
  if t not in tables: continue
  for old,p0 in d.execute('select legacy_model,payload from '+t+(' order by revision,legacy_model' if t==HISTORY else ' order by legacy_model')):
   p=json.loads(p0);lg=old.split(':')[3]; require(p['lane']==lane and lg in N,'crossed language/lane lineage')
   a=p.get('exact_scope_routing',p.get('exact_scope_lookup',{}));kids=set(a.values())-{old}
   keep=p.get('legacy_model_survives',False)
   require(kids and (old not in latest or latest[old]),'archived legacy resurrected')
   for k,m in a.items():
    if m==old: continue
    require(m.startswith(':'.join(old.split(':')[:4])+':'),'exact owner route escaped family')
    if k in moves:
     q=(p.get('revision'),k)
     require(t==HISTORY and supersessions.get(q)==(old,m) and moves[k]==old and q not in applied_supersessions,
         'unapproved duplicate scope model route')
     applied_supersessions.add(q)
    moves[k]=m
   evt[lg]+=1;delta[lg]-=int(not keep);latest[old]=keep
   shared=p.get('new_shared_child_source_models')
   if shared is not None:
    require(t==HISTORY and set(shared)==kids and not p.get('continuing_into_existing_children'),'shared new branch layout not exact')
    for child,src in shared.items():
     key=(p['revision'],child);require(old in src and len(src)==len(set(src)),'invalid shared-child origin')
     if key not in granted_new_children:delta[lg]+=1
     require(granted_new_children.setdefault(key,tuple(src))==tuple(src),'shared-child origins disagree')
     observed_new_child_parents.setdefault(key,set()).add(old)
   elif not p.get('continuing_into_existing_children'):delta[lg]+=len(kids)
 require(applied_supersessions==set(supersessions),'some exact current owner correction missing from lineage audit')
 for key,owners in granted_new_children.items():
  require(set(owners)==observed_new_child_parents[key],'missing source event for retained exact shared target')
 for s,m in sorted(moves.items()):
  exact=d.execute('select b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(s,)).fetchall()
  require(len(exact)==1 and exact[0][0]==m and json.loads(exact[0][1])['documented_model']==m,'correction reverted '+s)
 for old,keep in latest.items():
  require(bool(d.execute('select 1 from stage643_model_rank where model=?',(old,)).fetchone())==keep,'incorrect active legacy state')
 shelves=[]
 out.mkdir(parents=True,exist_ok=True)
 census={};ordinary={}
 for l,n in N.items():
  totals=d.execute("select count(*) from stage643_model_rank where json_extract(payload,'$.language')=?",(l,)).fetchone()[0]
  require(totals==n+delta[l],'model census differs from reviewed split lineage per language')
  c=0;s=0
  for old,p in d.execute("select model,payload from stage643_model_rank where json_extract(payload,'$.language')=? order by model",(l,)):
   q=json.loads(p);a=q['documented_candidates'];prefix=old.partition(':prefix:')[2]
   if not prefix or ':postroot:' in prefix or len(a)<2:
    continue
   ids={}
   for sid,lex in d.execute('select b.membership_id,m.lexeme_id from binding b join membership m on m.id=b.membership_id where b.model_id=? order by b.membership_id',(old,)):
    ids.setdefault(lex,[]).append(sid)
   require(set(ids)=={z['lexeme']for z in a},'candidate and scope census differ '+old)
   s+=len(a);c+=1
   shelves.append(dict(language=l,lane=lane,model=old,candidates=[dict(v, exact_active_scopes=ids[v['lexeme']])for v in a],
       classification='shared_prefix_not_proof_of_same_postroot_model_pending_exact_role_review',already_split_exacts_immutable=old in latest))
  census[l]=dict(canonical_models=totals,postroot_model_delta=delta[l],legacy_events=evt[l],
    nontrivial_prefix_buckets_remaining=c,lexical_bucket_incidences=s,
    reassignments=sum(m.split(':')[3]==l for m in moves.values()))
 payload=gzip.compress(''.join(canon(x)+'\n'for x in shelves).encode(),mtime=0)
 p=out/f'{lane}-remaining-shared-prefix-census.jsonl.gz';p.write_bytes(payload)
 r=dict(lane=lane,sqlite_sha256=digest(path),all_exact_owner_routes_still_active=True,
    ambiguous_prefix_bucket_census_is_not_unresolved_model_count=True,by_language=census,
    records_not_summed_across_lanes=True,scope_census_sha256=digest(p),global_certification_not_inferred=True)
 (out/f'{lane}-postroot-lineage-census.json').write_text(canon(r)+'\n')
 print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--index',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();export(a.index,a.out,a.lane)
