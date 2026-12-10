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
a=json.loads(subprocess.check_output([sys.executable,str(d/'dignity.py'),str(dbfile),*[str(d/k) for k in ('native.json.gz','bnc-split.json.gz','uk-split.json.gz')],sys.argv[2]]))
assert a['no_membership_or_frequency_mutation'] and len(a['rows'])==4
old='stage643:model:dign:en:prefix:negative:in'
for k in a['rows']:
 t=k['rank_table']; m=k['model']
 li=[lock(tb,'rank_table=? AND model=?',(t,old),sha) for tb,sha in sorted(k['archived'].items())]
 for rev in (126,147):li.append(lock(O+'_history','legacy_model=? AND revision=?',(old,rev),a['events'][str(rev)]))
 li.extend([lock(Q,'rank_table=? AND model=?',(t,old),k['predecessor_q_sha256']),lock(t,'model=?',(old,),k['predecessor_rank_sha256'])])
 rows.append(row(t,m,k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],[],li,k))
b=json.loads(subprocess.check_output([sys.executable,str(d/'deportation.py'),str(dbfile),str(d/'deportation'),sys.argv[2]]))
m=b['model'];old='stage643:model:port:en:prefix:away:de'
assert m=='stage643:model:port:en:latin-pivot:deportatio' and b['archives_preserved'] and not b['membership_changes']
for t,k in sorted(b['original_both_projections'].items()):
 li=[lock(tb,'rank_table=? AND model=?',(t,old),sha) for tb,sha in sorted(k['old_archives'].items())]
 li.extend([lock(O+'_history','legacy_model=? AND revision=129',(old,),b['owner_event_SHA']),lock(Q,'rank_table=? AND model=?',(t,old),k['live_legacy_pool_SHA'])])
 q,=db.execute('SELECT payload FROM '+Q+' WHERE rank_table=? AND model=?',(t,m)).fetchone()
 assert json.loads(q)['recorded_competitors']==[] and len(k['all_original_records'])==6
 floor=b['documented_floor'];mx=max([float(b['self_deportation_cap']['F_upper'])]+[z[-1] for z in k['all_original_records'] if z[1]=='deportee\tnoun'])
 rows.append(row(t,m,b['documented_incumbent'],[floor,floor],mx,k['live_rank_SHA'],k['live_pool_SHA'],[],li,
    dict(inherited_archive_roster=k,positive_terminal_routes=b['positive_routes'],exact_heads_and_protected_senses=b['exact_heads_and_protected_senses'],source_conservative_comparison=b['self_deportation_cap'],no_membership_or_frequency_mutation=True)))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
