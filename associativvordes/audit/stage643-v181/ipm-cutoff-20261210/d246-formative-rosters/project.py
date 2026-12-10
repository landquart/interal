"""Audit exact English projectio archived competitors: only the recorded pool."""
import argparse,hashlib,json,math,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def replay(base):
 c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def p(t,w,a):
  data,=c.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
  return json.loads(data),[t,w,list(a),h(data)]
 old='stage643:model:jac:en:prefix:forward:pro'
 m='stage643:model:jac:en:latin-pivot:projectio'
 mid='stage643:model:jac:en:latin-pivot:proiectum'
 pool='stage643_current_recorded_pool'; rank=('stage643_model_rank','stage643_working_rank')
 owners='stage643_owner_postroot_batch_model_split_history'; census='stage643_v181_reconciled_census'
 events,e=p(owners,'legacy_model=? AND revision=?',(old,128))
 assert events['authority']=='user_direct_correction' and not events['comparator_arrays_copied_to_children']
 assert events['exact_scope_routing']=={'et11:membership:5583':old,'et11:membership:5584':m,'et11:membership:5589':old}
 M,ml=p('membership','id=?',('et11:membership:5583',))
 E=json.loads((P/'evidence/project-dictionary.json').read_text())
 D={(s['word'],s['pos']):s for s in E}; assert len(D)==len(E)==5
 assert {s['line'] for s in E}=={4199,4200,46518,294185,970325}
 for r in D['project','noun'],D['project','verb']:
  assert r['etymology_text'].startswith('From Latin prōiectus, perfect passive participle of prōiciō')
 assert M['gloss'] in [g[-1] for g in D['project','noun']['glosses']]
 assert D['WikiProject','noun']['etymology_text'].startswith('Compound of wiki + project.')
 assert D['deproject','verb']['etymology_text'].endswith('From de- + project.')
 assert D['retroject','verb']['etymology_text'].endswith('Combination of retro- (“back”) + (pro)ject.')
 dual=(('WikiProject','noun'),('deproject','verb'))
 alt={}
 locks=[e,ml]
 for word,pos in dual:
  key=word+'\t'+pos
  id,=c.execute(f"SELECT id FROM {census} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(key,)).fetchone()
  x,l=p(census,'id=?',(id,)); s,=x['slots']; assert not x['supplementary_slots'] and s['status']=='prior_exact_scope_hold'
  src=D[word,pos]; assert s['source'][:4]==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',src['line'],0,src['sha256']] and s['glosses']==src['glosses'][0]
  alt[key]={'documented_exact_donor':src,'scope_hold_preserved':True,'census':id,'separate_from_projectio':True}
  locks.append(l)
 alt['retroject\tverb']={'documented_exact_donor':D['retroject','verb'],'scope_hold_preserved':True,'separate_from_projectio':True,'external_archive_only':True}
 for key in ('interproject\tadj','megaproject\tnoun','subproject\tnoun'):
  id,=c.execute(f"SELECT id FROM {census} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(key,)).fetchone()
  rr,ll=p(census,'id=?',(id,)); assert not rr['supplementary_slots'] and rr['slots']
  assert all(s.get('model')==mid or mid in json.dumps(s) for s in rr['slots']),key
  alt[key]={'independently_documented_branch':mid,'census':id,'scope_hold_preserved':True}
  locks.append(ll)
 rows=[]
 for t in rank:
  r,rl=p(t,'model=?',(m,));q,ql=p(pool,'rank_table=? AND model=?',(t,m,))
  f=q['representative_F_lower'];w=q['documented_representative']
  assert (w,f)==('et11:lexeme:5584',39.07880679406788) and not q['unbounded_or_overlapping_recorded_competitors']
  assert not q['recorded_competitors']
  arc=None; a1=locks.copy()
  for typ in ('shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   table='stage643_'+typ+'_disposition'
   z,l=p(table,'rank_table=? AND model=?',(t,old));a1.append(l)
   if arc is None:arc=z['recorded_competitors']
   assert arc==z['recorded_competitors']
  z,l=p('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,old));a1.append(l)
  rr,qq=events['original_rank'][t]
  orig=json.loads(qq)['recorded_competitors']
  # Owner v128 preimage may omit the separately frozen literal retroject row.
  assert set(map(tuple,orig))<=set(map(tuple,arc))
  assert len(arc)==9 and {u[1] for u in arc if u[-1]>=f}==set(alt)
  assert all(u[0]=='external' and math.isfinite(u[-1]) for u in arc)
  u=max(v[-1] for v in arc if v[1] not in alt)
  assert u<f
  d,=(x for x in r['documented_candidates'] if x['lexeme']==w);assert d['F'][0]==f and d['typed_frequency']
  rows.append(dict(rank_table=t,model=m,winner=w,F=d['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False,
   archive_locks=a1,maximum_possible_F=u,proof={'full_archived_pool':arc,'different_recorded_branches':alt}))
 return rows
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('base',type=Path)
 print(json.dumps(replay(arg.parse_args().base),ensure_ascii=False,sort_keys=True,indent=2))
