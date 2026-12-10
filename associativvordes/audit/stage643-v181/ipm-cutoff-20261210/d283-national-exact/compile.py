"""Recompute exact recorded German comparisons, keeping DEU unknown."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); p=Path(__file__).parent/'evidence'/'de'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split'; C='stage643_v181_reconciled_census'; qs='rank_table=? AND model=?'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h=None):
 sha=get(t,w,args)[1]
 if h is not None:assert h==sha
 return [t,w,list(args),sha]
g=json.loads(subprocess.check_output([sys.executable,str(p/'replay.py'),str(src),str(p)]))
assert g['archive_preserved'] and not g['global_certified'] and not g['membership_changes'] and not g['source_interval_changes']
m='stage643:model:struct:de:latin-pivot:constructio';old='stage643:model:struct:de:prefix:together:con'
assert [k for k,j in g['models'].items() if all(x['strict_recorded_only'] for x in j['ranks'].values())]==[m]
j=g['models'][m];w=f"et11:lexeme:{j['scoped_incumbent']}"
rows=[]
for t,rr in sorted(j['ranks'].items()):
 assert rr['strict_recorded_only'];rh,ph=rr['live']
 pp,h0=get(Q,qs,(t,m));r,h=get(t,'model=?',(m,));assert (h,h0)==(rh,ph)
 live=pp['recorded_competitors']; held=pp['unbounded_or_overlapping_recorded_competitors']; cc,=[v for v in r['documented_candidates'] if v['lexeme']==w]
 assert set(map(tuple,live))<=set(map(tuple,rr['full_original_roster']))
 ar=rr['range_proofs'];caps={k:float(v['arithmetic']['F']) for k,v in ar.items()}
 assert {e[1] for e in held}<=set(caps) and cc['typed_frequency'] and max(caps.values())<cc['F'][0]==j['floor']
 l=[lock('stage643_'+tab+'_disposition',qs,(t,old),sha) for tab,sha in rr['archive'].items()]
 ev=rr['owner_archive_SHA']; l.extend([lock(O,'legacy_model=?',(old,),ev[0]),lock(O+'_history','legacy_model=? AND revision=?',(old,159),ev[1]),lock('membership','id=?',('et11:membership:11291',),ev[-1])])
 for k,v in sorted(ar.items()):
  cen=v['census'];l.append(lock(C,'id=?',(cen['id'],),cen['SHA']))
  for z in cen['immutable_primary_proofs']:
   field='reading' if '_v48' in z['table'] else 'reading_key'
   ref=k if '\t' in k else next(y for y in ar if '\t' in y and y.split('\t',1)[0].casefold()==k.casefold())
   lc=[m,ref,z['key']]
   cr=db.execute(f'SELECT payload FROM {z["table"]} WHERE reference=? AND {field}=?',(ref,z['key'])).fetchall()
   assert len(cr)==1 and hashlib.sha256(cr[0][0].encode()).hexdigest()==z['SHA']
   l.append(lock(z['table'],f'reference=? AND {field}=?',(ref,z['key']),z['SHA']))
 rows.append(dict(rank_table=t,model=m,winner=w,F=cc['F'],live_rank_sha256=rh,live_q_sha256=ph,
       maximum_possible_F=max(caps.values()),live_edges=live,held_edges=held,new_edges=[e[:3]+[caps[e[1]]] if e in held else e for e in live],archive_locks=l,
       recorded_only=True,coverage_complete=False,global_certified=False,proof=ar,source_extracts=g['source_extracts']))
assert len(rows)==2
b=Path(sys.argv[2]);p=Path(__file__).parent/'evidence'/'ced'
a=json.loads(subprocess.check_output([sys.executable,str(p/'replay.py'),str(src),str(p/'native.json.gz'),str(b),*(str(p/(k+'.json.gz')) for k in ('bnc','uk','subtitles'))]))
assert len(a['rows'])==len(a['holds'])==2 and a['no_membership_or_frequency_mutation']
for z in a['rows']:
 t,m,w=z['rank_table'],z['model'],z['winner']
 rp,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,))
 assert ph==z['live_q_sha256'] and rh==z['live_rank_sha256'] and z['maximum_possible_F']<z['F'][0]
 live=rp['recorded_competitors']; held=rp['unbounded_or_overlapping_recorded_competitors']
 assert all(k[1] in z['source_proofs'] for k in live)
 caps={e[1]:z['source_proofs'][e[1]]['F_max'] for e in held}
 assert all(0<=caps[e[1]]<z['F'][0]<e[-1] for e in held)
 l=[lock(tab,qs,(t,m),sha) for tab,sha in z['archived'].items()]
 l.extend([lock(O,'legacy_model=?',(m,),z['exact_route_owner_SHA']),lock('membership','id=?',('et11:membership:2450',))])
 for k,v in sorted(z['related_rank_locks'].items()):
  l.extend([lock(Q,qs,(t,k),v['live_q_sha256']),lock(t,'model=?',(k,),v['live_rank_sha256'])])
 rows.append(dict(z,live_edges=live,held_edges=held,new_edges=[e[:3]+[caps[e[1]]] if e in held else e for e in live],archive_locks=l,source_extracts=a['source_hashes']))
assert len(rows)==4
history=Path(__file__).parent/'evidence'/'history'/'nonexistent.json'
hist=json.loads(history.read_bytes()); sid=hist['finding']['scope']
assert sid=='et11:membership:3975' and hist['word']=='nonexistent' and hist['protected_unchanged'] and not hist['admission_or_binding_change'] and not hist['decisive_for_all_alternatives']
t='stage643_national_residual_reconciliation'
cur,ch=get(t,'id=?',(sid,));assert ch==hist['parent_reconciliation_SHA'] and cur['locked'] and cur['status']=='historical_alternatives_not_resolved' and cur['models']==hist['historical_models_preserved']
assert not db.execute("SELECT 1 FROM stage643_national_history_evidence WHERE id=?",(sid,)).fetchall()
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True,historical_evidence=hist),ensure_ascii=False,sort_keys=True,indent=2))
