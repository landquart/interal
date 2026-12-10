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
a=launch('four.py',d/'native.json',d/'bnc-split.json',d/'uk-split.json',d/'bnc-alias.json',d/'uk-alias.json',d/'bnc-orific-shell.json',d/'en_lookup.gz',sys.argv[2])
assert not a['holds']
names={'animosus':'animose\tadj','co':'coexister\tnoun','strictura':'stricturing\tadj','orificium':'orificial\tadj'}
for k in a['rows']:
 t=k['rank_table'];m=k['model'];ref=names[m.split(':')[-1]]
 f='et11:family:'+m.split(':')[2]
 li=[]
 for tb,pin in sorted(k['archived'].items()):
  if tb=='stage643_v11_exact_scope_rank_pruning':
   li.append(lock(tb,'rank_table=? AND model=? AND scope=?',(t,m,'et11:membership:3975'),pin))
  else:li.append(lock(tb,'rank_table=? AND model=?',(t,m),pin))
 li.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(f,ref),k['census_sha256']))
 e=k['live_recorded_competitors'];assert len(e)==1 and e[0][1]==ref
 rr=row(t,m,k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],e,li,k)
 rr.update(held_edges=e,new_edges=[e[0][:3]+[k['external_ceiling_F']]])
 rows.append(rr)
b=launch('two.py',d/'benevolens',sys.argv[2],d/'en_lookup.gz')
for m,pack in sorted(b['models'].items()):
 assert pack['all_strict']
 floor=pack['F_floor']
 for t,k in sorted(pack['projections'].items()):
  li=[lock(tb,'rank_table=? AND model=?',(t,m),sha) for tb,sha in sorted(k['archive_SHAs'].items())]
  for z in pack['exact_frozen_roster'].values():
   if 'census' in z:li.append(lock(C,'id=?',(z['census'],),z['census_SHA']))
  live,=db.execute('SELECT payload FROM '+Q+' WHERE rank_table=? AND model=?',(t,m)).fetchone()
  live=json.loads(live); e=live['recorded_competitors']; held=live['unbounded_or_overlapping_recorded_competitors']; assert e==k['all_original_edges']
  caps={x:float(d['F_upper']) for x,d in k['candidate_bounds'].items()}; assert {w[1] for w in held}==set(caps)
  new=[x[:3]+[caps[x[1]]] if x[1] in caps else x for x in e]
  r,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(m,)).fetchone()
  doc=json.loads(r)['documented_candidates'];win=pack['incumbent']
  assert any(v['lexeme']==win and v['F']==[floor,floor] for v in doc)
  mx=max([x[-1] for x in new]+[v['F'][1] for v in doc if v['lexeme']!=win])
  rr=row(t,m,win,[floor,floor],mx,k['live_rank_SHA'],k['live_pool_SHA'],e,li,{'archived_frozen_roster':pack['exact_frozen_roster'],'candidate_bounds':k['candidate_bounds'],'protected_scopes_unchanged':True})
  rr.update(held_edges=held,new_edges=new)
  rows.append(rr)
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
