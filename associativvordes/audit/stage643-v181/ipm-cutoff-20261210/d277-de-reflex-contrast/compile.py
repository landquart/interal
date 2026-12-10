"""Combine one structural comparison guard with precise pooled frequency envelopes."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);b=Path(sys.argv[2]);d=Path(__file__).parent
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool';O='stage643_owner_postroot_batch_model_split_history';qs='rank_table=? AND model=?'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h):
 assert h==get(t,w,args)[1]
 return [t,w,list(args),h]
def replay(p,*args):
 return json.loads(subprocess.check_output([sys.executable,str(p),str(src),*map(str,args)]))
p=d/'evidence'/'three'
g=replay(p/'replay.py',p,b)
assert g['archive_preserved'] and not g['membership_changes'] and not g['source_interval_changes']
oldmap={'suspensio':'pend:en:prefix:under:sub','corruptio':'rup:en:prefix:intensive:con','decessor':'ced:en:prefix:away:de'}
rows=[]
for m,j in sorted(g['models'].items()):
 assert all(x['all_strict_by_analytical_scope'] for x in j['ranks'].values())
 old='stage643:model:'+oldmap[m.split(':')[-1]]
 w='et11:lexeme:'+str(j['scoped_incumbent']);floor=j['floor']
 for t,k in sorted(j['ranks'].items()):
  assert k['all_strict_by_analytical_scope']
  rh,ph,oh=k['live']
  q,h=get(Q,qs,(t,m));r,h0=get(t,'model=?',(m,));assert (h0,h)==(rh,ph)
  live,held=q['recorded_competitors'],q['unbounded_or_overlapping_recorded_competitors']
  rr,=[x for x in r['documented_candidates'] if x['lexeme']==w]
  assert rr['typed_frequency'] and rr['F'][0]==floor
  l=[lock('stage643_'+tab+'_disposition',qs,(t,old),sha) for tab,sha in sorted(k['archive'].items())]
  if oh:l.append(lock(Q,qs,(t,old),oh))
  else:assert not db.execute('SELECT 1 FROM '+Q+' WHERE '+qs,(t,old)).fetchone()
  l.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),sha) for rev,sha in j['owner_pins'])
  scores={ref:float(v['arithmetic']['F']) for ref,v in k['range_proofs'].items()}
  new=[x[:3]+[scores[x[1]]] if x in held else x for x in live]
  protected=[]; protected_max=0.0
  ip=k['protected_exact_internal_sibling_proof']
  if ip:
   assert m.endswith(':decessor')
   protected=ip['edges']; assert len(protected)==1 and protected[0] in k['full_original_roster']
   g0=ip['proof'];sc=g0['protected_exact_source_scope'];protected_max=float(g0['F']);assert protected_max<floor
   l.extend([lock('stage643_exact_national_recorded_rosters_d258',qs,('stage643_model_rank','stage643:model:ced:en:latin-pivot:recessio'),g0['source_model_bound_SHA']),lock('residual','id=?',(sc['scope'],),sc['residual_sha256']), lock('intake_identity','id=?',(sc['scope'],),sc['intake_sha256']),lock('ipm_lexeme','id=?',(sc['lexeme'],),sc['ipm_scope_sha256']),lock('stage643_frequency_replay','lexeme_id=?',(sc['lexeme'],),sc['replay_sha256'])])
  maximum=max([protected_max,*scores.values(),*[z[-1] for z in new],
    *[z[-1] for z in k['full_original_roster'] if z[1] not in scores and z[1] not in k['exact_competitor_contrasts'] and z not in protected]])
  assert maximum<floor
  rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
      maximum_possible_F=maximum,live_edges=live,held_edges=held,new_edges=new,archive_locks=l,
      recorded_only=True,coverage_complete=False,global_certified=False,proof=dict(k,source_extracts=g['source_extracts'])))
assert len(rows)==6
rows.extend(replay(d/'compile-de.py')['records'])
assert len(rows)==8
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
