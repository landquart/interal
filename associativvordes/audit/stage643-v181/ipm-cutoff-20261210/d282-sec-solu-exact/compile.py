"""Recompute exact English dissection and soluble recorded comparisons."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src,b=map(Path,sys.argv[1:]); p=Path(__file__).parent/'evidence'/'three'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'; qs='rank_table=? AND model=?'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h=None):
 sha=get(t,w,args)[1]
 if h is not None:assert h==sha
 return [t,w,list(args),sha]
g=json.loads(subprocess.check_output([sys.executable,str(p/'replay.py'),str(src),str(p),str(b)]))
assert g['archive_preserved'] and not g['global_certified'] and not g['membership_changes'] and not g['source_interval_changes']
rows=[]
for m,j in sorted(g['models'].items()):
 w=f"et11:lexeme:{j['scoped_incumbent']}"
 for t,rr in sorted(j['ranks'].items()):
  assert rr['strict'];rh,ph=rr['live']
  pp,h0=get(Q,qs,(t,m));r,h=get(t,'model=?',(m,));assert (h,h0)==(rh,ph)
  live=pp['recorded_competitors'];cc,=[v for v in r['documented_candidates'] if v['lexeme']==w]
  assert sorted(live)==rr['full_original_roster']==sorted(pp['unbounded_or_overlapping_recorded_competitors'])
  ar=rr['range_proofs'];caps={k:float(v['arithmetic']['F']) for k,v in ar.items()}
  assert set(caps)=={e[1] for e in live} and cc['typed_frequency'] and max(caps.values())<cc['F'][0]==j['floor']
  l=[lock('stage643_'+tab+'_disposition',qs,(t,old),sha) for old,arc in rr['archive'].items() for tab,sha in arc.items()]
  l.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),sha) for old,rev,sha,*_ in j['owner_pins'])
  l.extend(lock(C,'id=?',(e['census']['census_key'],),e['census']['census_SHA']) for e in ar.values())
  l.append(lock('membership','id=?',(f"et11:membership:{j['scoped_incumbent']}",)))
  rows.append(dict(rank_table=t,model=m,winner=w,F=cc['F'],live_rank_sha256=rh,live_q_sha256=ph,
       maximum_possible_F=max(caps.values()),live_edges=live,held_edges=live,new_edges=[e[:3]+[caps[e[1]]] for e in live],archive_locks=l,
       recorded_only=True,coverage_complete=False,global_certified=False,proof=ar,source_extracts=g['source_extracts']))
assert len(rows)==4
p=Path(__file__).parent/'evidence'/'cred'
a=json.loads(subprocess.check_output([sys.executable,str(p/'replay.py'),str(src),str(p/'native.json.gz'),str(b),*(str(p/(k+'.json.gz')) for k in ('bnc','uk','subtitles'))]))
assert len(a['rows'])==len(a['holds'])==2 and a['no_membership_or_frequency_mutation']
for z in a['rows']:
 t,m,w=z['rank_table'],z['model'],z['winner']
 rp,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,))
 assert ph==z['live_q_sha256'] and rh==z['live_rank_sha256'] and z['maximum_possible_F']<z['F'][0]
 live=rp['recorded_competitors']; held=rp['unbounded_or_overlapping_recorded_competitors']
 assert all(k[1] in z['source_proofs'] for k in live)
 caps={e[1]:z['source_proofs'][e[1]]['frequencies']['F_max'] for e in held}
 assert all(0<=caps[e[1]]<z['F'][0]<e[-1] for e in held)
 l=[lock(tab,qs,(t,old),sha) for old,arc in z['archived'].items() for tab,sha in arc.items()]
 old='stage643:model:cred:en:prefix:negative:in'
 l.extend(lock(O,'legacy_model=? AND revision=?',(old,int(rev)),h['event_SHA']) for rev,h in z['owner_originals'].items())
 l.append(lock('membership','id=?',('et11:membership:3143',)))
 for k,v in sorted(z['source_proofs'].items()):
  if v.get('exact_metadata'):
   ref=k if '\t' in k else {'discredible':'discredible\tadj','incredibility':'incredibility\tnoun'}[k]
   l.append(lock(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:cred' AND json_extract(payload,'$.reference')=?",(ref,),v['exact_metadata']['census_SHA']))
 rows.append(dict(z,live_edges=live,held_edges=held,new_edges=[e[:3]+[caps[e[1]]] if e in held else e for e in live],archive_locks=l,source_extracts=a['source_hashes']))
assert len(rows)==6
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
