#!/usr/bin/env python3
"""Independent full SQLite diff of exact serial joins to already-authoritative children."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
LEG='stage643_owner_postroot_batch_model_split_history';ROUTES='stage643_owner_postroot_batch_scope_route_history';REV='stage643_owner_postroot_batch_revisions'
RANK=('stage643_model_rank','stage643_working_rank');POOL='stage643_current_recorded_pool'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def run(pre,post,proof,lane):
 p=json.loads(proof.read_bytes())['lanes'][lane]; models={x['old_model']for x in p}|{x['new_model']for x in p};scopes={x['scope']for x in p}
 children={x['new_model']for x in p};old={x['old_model']for x in p}
 require(len(p)==len(scopes)==2 and len(children)==1,'wrong exact child roster')
 u=lambda f:f.resolve().as_uri()+'?mode=ro&immutable=1'
 with sqlite3.connect(u(post),uri=True)as db:
  db.execute('attach ? as anchor',(u(pre),))
  d=lambda sc:dict(db.execute('select name,sql from '+sc+'.sqlite_schema where name not like \'sqlite_%\''))
  require(d('anchor')==d('main'),'unexpected schema for existing target route')
  def same(t,cl=None,ignore=()):
   f='select * from {}."'+t+'"'
   cond=' where "'+cl+'" not in ('+','.join('?'*len(ignore))+')'if cl else ''
   require(all(a==b for a,b in itertools.zip_longest(db.execute(f.format('anchor')+cond,ignore),db.execute(f.format('main')+cond,ignore))),
     'unrelated rows changed '+t)
  for t, in db.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   if t in {'membership','binding'}:same(t, 'id'if t=='membership'else 'membership_id',tuple(sorted(scopes)))
   elif t in {'model',POOL,*RANK}:same(t,'id'if t=='model'else 'model',tuple(sorted(models)))
   elif t in (LEG,ROUTES,REV):same(t,'revision',(137,))
   else:same(t)
  for x in p:
   m=x['old_model'];n=x['new_model'];s=x['scope']
   k,=db.execute('select legacy_model,child_model,payload from '+ROUTES+' where revision=137 and scope=?',(s,))
   require(tuple(k[:2])==(m,n),'route lineage not guaranteed')
   a,=db.execute('select * from anchor.binding where membership_id=?',(s,));b,=db.execute('select * from main.binding where membership_id=?',(s,))
   require(a[1]==m and b[1]==n and a[2:]==b[2:],'source F changed upon joining existing child')
   a0,=db.execute('select * from anchor.membership where id=?',(s,));a1,=db.execute('select * from main.membership where id=?',(s,))
   h0=json.loads(a0[-1]);h1=json.loads(a1[-1]);require(a0[:-1]==a1[:-1] and json.loads(k[2])['original_membership_payload']==a0[-1],'existing scope identity evidence changed')
   require(all(h0[k]==h1[k] for k in h0 if k not in ('documented_model','first_postroot_formative')) and h1['documented_model']==n,'primary source evidence diff')
   q,=db.execute('select payload from '+LEG+' where revision=137 and legacy_model=?',(m,)); rec=json.loads(q[0])
   require(rec['continuing_into_existing_children'] and n in rec['existing_child_preimages'] and rec['exact_scope_routing'][s]==n,'exact prior target route not archived')
  for n in sorted(children|old):
   for t in RANK:
    before,=db.execute('select payload from anchor.'+POOL+' where model=? and rank_table=?',(n,t))
    after=db.execute('select payload from main.'+POOL+' where model=? and rank_table=?',(n,t)).fetchall()
    if not after:
     require(n in old and n not in children,'authoritative child retired unexpectedly')
     continue
    a,b=json.loads(before[0]),json.loads(after[0][0])
    want='coverage_recheck_required' if len(b['possible_documented_representatives'])==1 else 'documented_intervals_overlap'
    require(a['recorded_competitors']==b['recorded_competitors'] and b['status']==want and b['possible_documented_representatives'] and not b['strict_recorded_representative']and not b['global_certified'],'inherited cap array or certification drift')
    nt,=db.execute('select payload from main.'+t+' where model=?',(n,))
    q=json.loads(nt[0])
    require({z['lexeme']for z in q['documented_candidates']}=={z[0]for z in db.execute('select m.lexeme_id from binding b join membership m on b.membership_id=m.id where b.model_id=?',(n,))} and not q[KEY] and q['new_or_changed_model_competitor_coverage_requires_recheck']and q['current_recorded_pool_status']==b['status'],'incorrect target model roster')
  return dict(lane=lane,input_sha256=digest(pre),output_sha256=digest(post),exact_serial_scope_count=len(scopes),authoritative_models=len(children),migrated_exact_scope_ids=sorted(scopes),frequency_admission_and_old_caps_unchanged=True,existing_new_models_created=0)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('old','new','packet'):p.add_argument(k,type=Path)
 p.add_argument('lane');a=p.parse_args();print(canon(run(a.old,a.new,a.packet,a.lane)))
