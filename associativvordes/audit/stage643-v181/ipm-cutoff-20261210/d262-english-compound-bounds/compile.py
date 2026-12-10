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
rows=launch('jurisdiction.py',sys.argv[2],sys.argv[3])
def assembled(t,m,w,F,upper,rh,qh,archives,pins,coverage,details):
 assert upper<F[0]
 li=[lock(tb,'rank_table=? AND model=?',(t,m),sha) for tb,sha in sorted(archives.items())]
 q,=db.execute('select payload from '+Q+' where rank_table=? and model=?',(t,m)).fetchone()
 q0=json.loads(q);before=q0['recorded_competitors']; held=q0['unbounded_or_overlapping_recorded_competitors']
 assert set(coverage)=={e[1] for e in held}
 new=[e[:3]+[coverage[e[1]]] if e[1] in coverage else e for e in before]
 assert all(z[-1]<F[0] for z in new)
 rr=row(t,m,w,F,upper,rh,qh,before,li+pins,details)
 rr.update(held_edges=held,new_edges=new)
 rows.append(rr)
a=launch('creation.py',d/'creation',sys.argv[2]); assert a['all_four_strict']
for t,k in sorted(a['projections'].items()):
 pin=[lock(C,'id=?',(z['census'],),z['census_SHA']) for z in a['exact_frozen_roster'].values()]
 caps={v:float(r['F_upper']) for v,r in k['candidate_bounds'].items()}
 fl=a['F_floor']
 ri,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(a['model'],)).fetchone()
 doc=json.loads(ri)
 assert any(x['lexeme']==a['incumbent'] and x['F']==[fl,fl] for x in doc['documented_candidates'])
 mx=max([*caps.values(),*[z['F'][1] for z in doc['documented_candidates'] if z['lexeme']!=a['incumbent']],*[z[-1] for z in k['all_original_edges'] if z[1] not in caps]])
 assembled(t,a['model'],a['incumbent'],[fl,fl],mx,k['live_rank_SHA'],k['live_pool_SHA'],k['archive_SHAs'],pin,caps,
    {'exact_guards':k,'native_scope_proofs':a['exact_frozen_roster'],'source_points_written':False})
g=launch('compound.py',d/'native.json',d/'bnc-split.json',d/'uk-split.json',sys.argv[2]);assert not g['holds']
for k in g['rows']:
 ref='birectangular\tadj' if 'rectangulus' in k['model'] else 'circumventive\tadj'
 fam='et11:family:'+k['model'].split(':')[2]
 pin=lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(fam,ref),k['census_sha256'])
 assembled(k['rank_table'],k['model'],k['winner'],k['F'],k['maximum_possible_F'],k['live_rank_sha256'],k['live_q_sha256'],k['archived'],[pin],{ref:k['external_ceiling_F']},k)
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
