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
v=json.loads(subprocess.check_output([sys.executable,str(d/'aberration.py'),str(dbfile),str(d/'err'),str(d/'err'),sys.argv[2]]))
old='stage643:model:err:en:prefix:away:ab'; m=v['model']; assert m=='stage643:model:err:en:latin-pivot:aberratio'
floor=v['documented_floor']
for t,k in sorted(v['original_both_projections'].items()):
 li=[lock(tb,'rank_table=? AND model=?',(t,old),sha) for tb,sha in sorted(k['old_archives'].items())]
 li.extend([lock(O+'_history','legacy_model=? AND revision=126',(old,),v['owner_event_SHA']),lock(Q,'rank_table=? AND model=?',(t,old),k['live_legacy_pool_SHA'])])
 for z in v['exact_heads_and_protected_senses'].values():li.append(lock(C,'id=?',(z['census'],),z['census_SHA']))
 for sid,z in v['current_owner'].items():li.append(lock('membership','id=?',(sid,),z['record_sha256']))
 zz=v['exact_other_branch']['aberrantly\tadv'];li.append(lock(C,'id=?',('8f28dfb4d981bc4554625e17545ca39f9e29f5e69ae1b10a13b8100bb9f5c601',),zz['census_sha']))
 maximum=max(float(w['F_upper_even_if_UK_double_padded']) for w in k['bounds'].values())
 rows.append(row(t,m,v['documented_incumbent'],[floor,floor],maximum,k['live_rank_SHA'],k['live_pool_SHA'],[],li,
    dict(inherited_archive_roster=k,exact_other_branch=v['exact_other_branch'],exact_heads_and_protected_senses=v['exact_heads_and_protected_senses'],worst_case_even_with_UK_padding=True)))
a=json.loads(subprocess.check_output([sys.executable,str(d/'valord.py'),str(dbfile),str(d/'native.json.gz'),str(d/'bnc-split.json.gz'),str(d/'uk-split.json.gz'),sys.argv[2],str(d/'prevalency-prior.json.gz')]))
assert a['no_membership_or_frequency_mutation'] and len(a['rows'])==4
oldmodels={'val':('stage643:model:val:en:prefix:before:prae',130),'ordin':('stage643:model:ordin:en:prefix:under:sub',165)}
for k in a['rows']:
 t=k['rank_table']; m=k['model'];fam=m.split(':')[2];old,rev=oldmodels[fam]
 li=[lock(tb,'rank_table=? AND model=?',(t,old),sha) for tb,sha in sorted(k['archived'].items())]
 li.extend([lock(O+'_history','legacy_model=? AND revision=?',(old,rev),k['owner_event_sha256']),lock(Q,'rank_table=? AND model=?',(t,old),k['predecessor_q_sha256']),lock(t,'model=?',(old,),k['predecessor_rank_sha256'])])
 if fam=='val':
  li.append(lock('stage643_v24_explicit_historical_wrong_model_guards','rank_table=? AND model=?',(t,old),k['valuation_already_documented_wrong_route']['V24_existing_exact_authority_sha']))
 rows.append(row(t,m,k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],[],li,k))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
