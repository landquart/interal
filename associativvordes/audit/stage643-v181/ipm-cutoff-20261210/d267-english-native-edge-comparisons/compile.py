"""Recompute exact historical roster certificates on a read-only D257 index."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
d=Path(__file__).parent/'evidence'; dbfile=Path(sys.argv[1]); db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split'
C='stage643_v181_reconciled_census'
def replay(file,*paths):
 return json.loads(subprocess.check_output([sys.executable,str(d/file),str(dbfile),*[str(d/x) for x in paths]]))
def lock(t,w,ks,pin):
 v,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 assert hashlib.sha256(v.encode()).hexdigest()==pin,(t,w,ks,pin)
 return [t,w,list(ks),pin]
def row(t,m,w,F,upper,rh,qh,ee,ll,detail):
 assert upper<F[0]
 return dict(rank_table=t,model=m,winner=w,F=F,live_rank_sha256=rh,live_q_sha256=qh,
             live_edges=ee,archive_locks=ll,recorded_only=True,coverage_complete=False,
             global_certified=False,maximum_possible_F=upper,proof=detail)
def launch(program,*paths):return json.loads(subprocess.check_output([sys.executable,str(d/program),str(dbfile),*map(str,paths)]))
rows=[]
def make(t,m,w,F,cap,rh,ph,old,ll,vals,proof):
 event,=db.execute('SELECT payload FROM '+Q+' WHERE rank_table=? AND model=?',(t,m)).fetchone()
 event=json.loads(event);held=event['unbounded_or_overlapping_recorded_competitors']
 assert event['recorded_competitors']==old and set(vals)=={z[1] for z in held}
 new=[z[:3]+[vals[z[1]]] if z[1] in vals else z for z in old]
 assert all(z[-1]<F[0] for z in new)
 rr=row(t,m,w,F,cap,rh,ph,old,ll,proof)
 rr.update(held_edges=held,new_edges=new)
 rows.append(rr)
for m,o in sorted(launch('fluctus.py',d/'fluctus',sys.argv[2])['models'].items()):
 assert o['all_strict']; floor=o['F_floor']
 for t,k in sorted(o['projections'].items()):
  ll=[lock(tb,'rank_table=? AND model=?',(t,m),sha) for tb,sha in sorted(k['archive_SHAs'].items())]
  if k['prior_v58']:
   ll.append(lock('stage643_v58_exact_wrong_latin_donor_rank_guards','rank_table=? AND model=?',(t,m),k['prior_v58']['payload_SHA']))
  for z in o['exact_frozen_roster'].values():
   if 'census' in z:ll.append(lock(C,'id=?',(z['census'],),z['census_SHA']))
  scores={ref:float(q['F_upper']) for ref,q in k['candidate_bounds'].items()}
  r,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(m,)).fetchone()
  other=[z['F'][1] for z in json.loads(r)['documented_candidates'] if z['lexeme']!=o['incumbent']]
  mx=max([*scores.values(),*other,*[z[-1] for z in k['current_edges'] if z[1] not in scores]])
  make(t,m,o['incumbent'],[floor,floor],mx,k['live_rank_SHA'],k['live_pool_SHA'],k['current_edges'],ll,scores,
    dict(exact_native_roster=o['exact_frozen_roster'],rank_proof=k,immutable_archive_protections=True))
a=launch('luminous.py',d/'native.json.gz',d/'bnc-split.json.gz',d/'uk-split.json.gz',sys.argv[2],d/'subtitles-with-lock.json.gz',d/'luminous-uk-original.json.gz')
assert a['no_lexical_IPM_mutation'] and a['no_db_writes']
for k in a['rows']:
 t=k['rank_table'];m=k['model']
 ll=[lock(tb,'rank_table=? AND model=?',(t,m),sha) for tb,sha in sorted(k['archived'].items())]
 for ref,v in sorted(k['scope_proofs'].items()):
  ll.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:lumin' AND json_extract(payload,'$.reference')=?",(ref,),v['census_sha']))
 vals={x:v['new_F_max'] for x,v in k['scope_proofs'].items()}
 make(t,m,k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],k['full_roster'],ll,vals,
      dict(k,exact_native_web_and_subtitle_duplicated_tokens_preserved_as_evidence=True))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
