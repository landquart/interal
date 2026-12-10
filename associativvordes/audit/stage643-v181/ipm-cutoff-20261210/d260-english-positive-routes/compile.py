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
p=json.loads(subprocess.check_output([sys.executable,str(d/'composition.py'),str(dbfile),str(d/'raw.json.gz'),str(d/'composition-bnc.json'),sys.argv[2]]))
for t,k in sorted(p['projections'].items()):
 old=p['legacy_model'];m=p['model']; li=[]
 for tb,pin in sorted(k['old_archive_SHAs'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.extend([lock(O,'legacy_model=?',(old,),p['exact_owner_event_SHA']),lock(Q,'rank_table=? AND model=?',(t,old),k['old_active_legacy_pool_SHA'])])
 for i,o in p['current_bindings'].items():li.append(lock('membership','id=?',(i,),o['record_sha256']))
 floor=p['documented_floor'];c=p['photocomposition_bound'];desc={t0:p[t0] for t0 in ('frozen_evidence','positive_routes','external_publisher_snapshots','photocomposition_bound')}
 mx=max([float(c['F_upper'])]+[z[-1] for z in k['exact_original_edges'] if z[-1]<floor]);assert len(k['exact_original_edges'])==13
 rows.append(row(t,m,p['documented_representative'],[floor,floor],mx,k['live_rank_SHA'],k['live_pool_SHA'],[],li,desc))
p=replay('devolution.py','native.json','volu-bnc.json.gz','volu-uk.json.gz','bnc-extra.json','web-review.json')
for k in p['rows']:
 t=k['rank_table'];old='stage643:model:volu:en:prefix:away:de';m=k['model']; li=[]
 for tb,pin in sorted(k['archived'].items()):li.append(lock(tb,'rank_table=? AND model=?',(t,old),pin))
 li.extend([lock(O+'_history','legacy_model=? AND revision=130',(old,),k['owner_event_sha256']), lock(Q,'rank_table=? AND model=?',(t,old),k['predecessor_q_sha256'])])
 rows.append(row(t,m,k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],k['old_live_edges'],li,k))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
