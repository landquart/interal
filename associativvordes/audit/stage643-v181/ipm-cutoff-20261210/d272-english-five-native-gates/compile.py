"""Reproduce and join independent exact-roster proofs on the same immutable snapshot."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); ba=Path(sys.argv[2]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
qs='rank_table=? AND model=?'
def load(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
def lock(t,w,ks,s):
 assert load(t,w,ks)[1]==s,(t,w,ks,s)
 return [t,w,list(ks),s]
def replay(e,*files):
 return json.loads(subprocess.check_output([sys.executable,str(e),str(src),*map(str,files)]))
def row(t,m,w,cap,qh,rh,locks,scores,detail):
 p,ph=load(Q,qs,(t,m));r,h=load(t,'model=?',(m,));assert (qh,rh)==(ph,h)
 live,held=p['recorded_competitors'],p['unbounded_or_overlapping_recorded_competitors']
 inc,=[z for z in r['documented_candidates'] if z['lexeme']==w]
 assert inc['typed_frequency'] and p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified']
 floor=inc['F'][0];assert cap < floor and inc['F'][0]==p['representative_F_lower']
 assert not r['open_prior_competitors'] and not r['open_internal_competitors']
 assert all(x['F'][1]<floor for x in r['documented_candidates'] if x['lexeme']!=w)
 new=[z[:3]+[scores[z[1]]] if z in held else z for z in live]
 assert all(z[-1]<floor for z in new)
 return dict(rank_table=t,model=m,winner=w,F=inc['F'],live_rank_sha256=rh,live_q_sha256=qh,
             archive_locks=locks,live_edges=live,held_edges=held,new_edges=new,recorded_only=True,coverage_complete=False,
             global_certified=False,maximum_possible_F=cap,proof=detail)
native=replay(d/'replay.py',d,ba)['records']
rows=[x for x in native if x['maximum_possible_F']<x['F'][0]]
assert len(rows)==8 and {x['model'] for x in native if x not in rows}=={'stage643:model:tend:en:prefix:direction:ad'}
p=d/'sequ';a=replay(p/'replay.py',p,ba)
assert a['archive_preserved'] and not a['membership_changes'] and not a['source_interval_changes']
for m,o in sorted(a['models'].items()):
 assert o['strict_all_recorded'];w='et11:lexeme:'+str(o['representative']);old=m if 'inspector' not in m else 'stage643:model:spec:en:prefix:direction:in'
 for t,k in sorted(o['archived_ranks'].items()):
  rh,qh,ph=k['current_SHA'];li=[lock('stage643_'+tab+'_disposition',qs,(t,old),h) for tab,h in sorted(k['archive_SHA'].items())]
  li.append(lock(Q,qs,(t,old),ph))
  li.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),h) for rev,h in o['owner_events'])
  li.extend(lock(C,'id=?',(z['census_id'],),z['SHA']) for z in o['exact_source_scopes'].values())
  li.extend(lock(C,'id=?',(z['census'],),z['record_SHA']) for z in k['incipient_alternate_routes'].values())
  scores={ref:float(v['F']) for ref,v in o['comparison_caps'].items()}
  maximum=max([*scores.values(),*[z[-1] for z in k['all_live'] if z[1] not in scores],
      *[z[-1] for zz in k['owner_original'] for z in zz[2] if z[1] not in scores and z[1] not in k['incipient_alternate_routes']]])
  rows.append(row(t,m,w,maximum,qh,rh,li,scores,dict(roster=k,exact_census=o['exact_source_scopes'],caps=o['comparison_caps'],source_extracts=a['source_extracts'])))
p=d/'reg'
a=replay(p/'replay.py',p/'native.json.gz',ba,*[p/(x+'.json.gz') for x in ('bnc','uk','subtitles','bnc-residual','uk-residual','subtitles-residual')])
assert a['no_membership_or_frequency_mutation'] and len(a['rows'])==4 and len(a['holds'])==2
for k in a['rows']:
 t=k['rank_table'];m=k['model'];ls=[]
 for old,z in sorted(k['archived'].items()):
  ls.extend(lock(tb,qs,(t,old),h) for tb,h in sorted(z['archived'].items()))
  ls.extend([lock(Q,qs,(t,old),z['predecessor_q_sha256']),lock(t,'model=?',(old,),z['predecessor_rank_sha256'])])
  for rev,s in sorted(z['historical_rank_hashes'].items()):
   if rev=='constructivus_q':ls.append(lock(Q,qs,(t,'stage643:model:struct:en:latin-pivot:constructivus'),s))
   else:ls.append(lock(O,'legacy_model=? AND revision=?',(old,int(rev)),s))
 scores={ref:val['F_max'] for ref,val in k['source_proofs'].items() if 'F_max' in val}
 assert all(z[1] in scores for z in k['previous_exact_live_edges'] if z[-1]>=k['F_lower'])
 rows.append(row(t,m,k['winner'],k['maximum_possible_F'],k['live_q_sha256'],k['live_rank_sha256'],ls,scores,k))
assert len(rows)==18
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),
    ensure_ascii=False,sort_keys=True,indent=2))
