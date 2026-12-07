#!/usr/bin/env python3
"""Independent all-table diff, exact owner intent and immutable prior proof regression."""
import argparse,hashlib,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
SUPER='stage643_owner_postroot_scope_route_supersessions'
OLD='stage643_owner_postroot_batch_scope_route_history'
HIST='stage643_owner_postroot_batch_model_split_history'
REV='stage643_owner_postroot_batch_revisions'
POOL='stage643_current_recorded_pool'
RANK=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
sha=lambda z:hashlib.sha256(z.encode()).hexdigest()
def run(a,b,packet,l):
 plan=json.loads(packet.read_text())['lanes'][l]
 require(len(plan)==2 and {q['language']for q in plan}=={'en','ru'},'missing independently proved parallel user pair')
 scope={r['scope']for r in plan};models={r[k]for r in plan for k in ('old_model','new_model')}
 uri=lambda f:f.resolve().as_uri()+'?mode=ro&immutable=1'
 with sqlite3.connect(uri(b),uri=True)as c:
  c.execute('attach ? as anchor',(uri(a),))
  d=lambda sc:dict(c.execute("select name,sql from "+sc+".sqlite_schema where name not like 'sqlite_%'"))
  aa,bb=d('anchor'),d('main')
  require(bb.keys()-aa.keys()=={SUPER} and all(bb[k]==v for k,v in aa.items()),'unrelated schema drift')
  def same(t,field=None,exclude=()):
   f='select * from {}."'+t+'"'
   cond=' where "'+field+'" not in ('+','.join('?'*len(exclude))+')'if field else ''
   require(all(a==b for a,b in itertools.zip_longest(c.execute(f.format('anchor')+cond,exclude),c.execute(f.format('main')+cond,exclude))),
     'unrelated rows changed '+t)
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   if t in {'membership','binding'}:same(t, 'id'if t=='membership'else 'membership_id',tuple(sorted(scope)))
   elif t in {'model',POOL,*RANK}:same(t,'id'if t=='model'else 'model',tuple(sorted(models)))
   elif t in (HIST,REV):same(t,'revision',(162,))
   else:same(t)
  ss=c.execute('select scope,old_model,new_model,prior_route_sha256,payload from '+SUPER+' where revision=162 order by scope').fetchall()
  require(len(ss)==2 and {z[0]for z in ss}==scope,'missing or duplicate corrected exact scope')
  by={x[0]:x[1:]for x in ss}
  for x in plan:
   i=x['scope']; anchor=x['exact_retained_tradition_scope']; old=x['old_model'];new=x['new_model']
   a0,=c.execute('select * from anchor.binding where membership_id=?',(i,))
   b0,=c.execute('select * from main.binding where membership_id=?',(i,))
   require(a0[1]==old and b0[1]==new and a0[2:]==b0[2:],'new branch binding moved frequency/fixed scope')
   b1,=c.execute('select model_id from main.binding where membership_id=?',(anchor,))
   q0,=c.execute('select payload from main.membership where id=?',(anchor,))
   require(b1[0]==old and sha(q0[0])==x['exact_retained_tradition_payload_sha256'],'tradition anchor was altered')
   history,=c.execute('select payload from main.'+OLD+' where scope=?',(i,)); u=by[i];v=json.loads(u[-1])
   require(u[:3]==(old,new,sha(history[0])) and u[2]==x['previous_active_route_sha256'] and v['prior_owner_route_payload']==history[0],
    'prior erroneous action was overwritten rather than corrected forward')
   for k in RANK:
    base,=c.execute('select payload from anchor.'+POOL+' where model=? and rank_table=?',(old,k))
    curr,=c.execute('select payload from main.'+POOL+' where model=? and rank_table=?',(old,k))
    child,=c.execute('select payload from main.'+POOL+' where model=? and rank_table=?',(new,k))
    a0,b0,d0=map(json.loads,(base[0],curr[0],child[0]))
    require(a0['recorded_competitors']==b0['recorded_competitors'] and not d0['recorded_competitors'] and not d0['coverage_complete'] and
       not d0['strict_recorded_representative'] and not d0['global_certified'] and not b0['global_certified'],'independent old caps or coverage altered')
    rp,=c.execute('select payload from main.'+k+' where model=?',(new,))
    z=json.loads(rp[0]);require({q['lexeme']:q['F']for q in z['documented_candidates']}=={x['lexeme']:x['expected_F']} and not z[KEY],
         'corrected model contains unrelated exact candidates')
  require(c.execute('pragma quick_check').fetchall()==[('ok',)]and not c.execute('pragma foreign_key_check').fetchall(),'sqlite state')
 return dict(lane=l,input_sha256=digest(a),output_sha256=digest(b),superseded_scopes=sorted(scope),prior_route_records_immutable=True,
   both_tradition_anchors_unchanged=True,source_F_membership_protection_and_unrelated_tables_unchanged=True,new_distinct_models=2)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('old','new','packet'):p.add_argument(k,type=Path)
 p.add_argument('lane');z=p.parse_args();print(canon(run(z.old,z.new,z.packet,z.lane)))
