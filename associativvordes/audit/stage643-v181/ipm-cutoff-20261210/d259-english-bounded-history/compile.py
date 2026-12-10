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
rows=[]
pat=replay('impatient.py','pat-lexical.json.gz','pat-bnc.json.gz','pat-uk.json.gz','bnc-split.json','split-web.json')
for p in pat['rows']:
 t=p['rank_table'];old='stage643:model:pat:en:prefix:negative:in';m=p['model']; li=[]
 for tb,pin in sorted(p['archived'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.append(lock(O+'_history','legacy_model=? AND revision=127',(old,),p['owner_event_sha256']))
 for y in p['source_proofs']:
  if 'source_census_sha256' in y:
   li.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:pat' AND json_extract(payload,'$.reference')=?",(y['edge'][1],),y['source_census_sha256']))
 rows.append(row(t,m,p['winner'],p['F'],p['maximum_possible_F'],p['live_rank_sha256'],p['live_q_sha256'],p['old_live_edges'],li,p))
fl=json.loads(subprocess.check_output([sys.executable,str(d/'reflection.py'),str(dbfile),str(d/'flex'),str(d/'flex-predecessor.json'),sys.argv[2]]))
pre=json.loads((d/'flex-predecessor.json').read_bytes())['models'][fl['model']]
for t,p in sorted(fl['projections'].items()):
 old=fl['legacy_model'];m=fl['model']; li=[]
 for tb,pin in sorted(p['old_archive_SHAs'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.append(lock(O+'_history','legacy_model=? AND revision=129',(old,),pre['owner_originals']['129-'+t]['owner_sha256']))
 for me in fl['separately_documented_routes'].values():
  wi=me['witness'];li.append(lock(C,'id=?',(wi['id'],),wi['payload_sha256']))
 floor=fl['documented_floor']; checks={e:float(v['F_upper_assuming_subtitles_unbounded']) for v in fl['numeric_bounds'].values() for e in v['explicit_recorded_edges']}
 mx=max(e[-1] if e[1] not in checks else checks[e[1]] for e in p['exact_original_edges'] if e[1] not in fl['separately_documented_routes'])
 detail={k:fl[k] for k in ('numeric_bounds','separately_documented_routes','subtitles_upper_2016','subtitles_upper_2018')}
 rows.append(row(t,m,fl['documented_representative'],[floor,floor],mx,p['live_rank_SHA'],p['live_pool_SHA'],[],li,detail))
rows.extend(json.loads(subprocess.check_output([sys.executable,str(d/'dissolution.py'),str(dbfile),sys.argv[2],sys.argv[3]])))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
