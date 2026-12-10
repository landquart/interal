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
rows=replay(d/'compile-guard.py')['records']
p=d/'evidence'/'quis'
a=replay(p/'replay.py',p/'native.json.gz',b,*[p/(x+'.json.gz') for x in ('bnc','uk','subtitles')])
assert a['no_membership_or_frequency_mutation'] and len(a['rows'])==4
for k in a['rows']:
 t,m=k['rank_table'],k['model']
 q,h=get(Q,qs,(t,m));live=q['recorded_competitors'];held=q['unbounded_or_overlapping_recorded_competitors']
 assert h==k['live_q_sha256'] and live==k['previous_exact_live_edges']
 l=[lock(tb,qs,(t,m),sha) for tb,sha in sorted(k['archived'].items())]
 l.extend(lock(O,'legacy_model=? AND revision=?',(m,z['revision']),z['owner_event_sha256']) for z in k['owner_events'])
 for mm,g in sorted(k['live_group_hashes'].items()):
  l.extend([lock(Q,qs,(t,mm),g['pool_sha256']), lock(t,'model=?',(mm,),g['rank_sha256'])])
 l.append(lock('stage643_v23_exact_protected_rank_scope_pruning',qs,(t,m),k['prior_protected_archive_pruning']['unchanged_proof_sha256']))
 floor=k['F_lower']; scores={ref:v['F_max'] for ref,v in k['source_proofs'].items() if 'F_max' in v}
 new=[x[:3]+[scores[x[1]]] if x in held else x for x in live]
 assert all(z[-1] < floor for z in new) and k['maximum_possible_F'] < floor
 rows.append(dict(rank_table=t,model=m,winner=k['winner'],F=k['F'],live_rank_sha256=k['live_rank_sha256'],
    live_q_sha256=h,maximum_possible_F=k['maximum_possible_F'],live_edges=live,held_edges=held,new_edges=new,
    archive_locks=l,recorded_only=True,coverage_complete=False,global_certified=False,proof=k))
p=d/'evidence'/'three'
g=replay(p/'replay.py',p,b)
assert g['archive_preserved'] and not g['membership_changes'] and not g['source_interval_changes']
oldmap={'recognitio':'cogn:en:prefix:back:re','conventio':'ven:en:prefix:together:con','extensus':'tend:en:prefix:outward:ex'}
for m,j in sorted(g['models'].items()):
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
  l.append(lock(Q,qs,(t,old),oh))
  l.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),sha) for rev,sha in j['owner_pins'])
  scores={ref:float(v['arithmetic']['F']) for ref,v in k['range_proofs'].items()}
  new=[x[:3]+[scores[x[1]]] if x in held else x for x in live]
  maximum=max([*scores.values(),*[z[-1] for z in new],
    *[z[-1] for z in k['full_original_roster'] if z[1] not in scores and z[1] not in k['exact_competitor_contrasts']]])
  assert maximum<floor
  rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
      maximum_possible_F=maximum,live_edges=live,held_edges=held,new_edges=new,archive_locks=l,
      recorded_only=True,coverage_complete=False,global_certified=False,proof=dict(k,source_extracts=g['source_extracts'])))
assert len(rows)==12
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),
   ensure_ascii=False,sort_keys=True,indent=2))
