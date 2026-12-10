"""True complement of already audited divert/diversus carrier comparisons."""
import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
v='stage643:model:vert:en:prefix:away:dis';s='stage643:model:vert:en:latin-pivot:diversus';m='stage643:model:vert:en:latin-pivot:diversio'
qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks):
 q,x=get(t,w,ks);locks.append([t,w,list(ks),x]);return q
archs=[save(O,'legacy_model=? AND revision=?',(v,rev)) for rev in (136,151)]
assert all(e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children'] for e in archs)
assert archs[0]['exact_scope_routing']['et11:membership:12484']==s and archs[1]['exact_scope_routing']['et11:membership:12479']==m
for i,to in ((12478,v),(12479,m),(12484,s)):
 k=f'et11:membership:{i}'; q=save('membership','id=?',(k,))
 assert q['documented_model']==to and db.execute('SELECT model_id FROM binding WHERE membership_id=?',(k,)).fetchone()==(to,)
lex={x['word']:x for x in json.loads(gzip.decompress((d/'vert.json.gz').read_bytes())) if x['word'] not in ('diverse',)}
assert 'Medieval Latin diversiō' in lex['diversion']['etymology_text']
forms=[
('diverseness','noun','From diverse + -ness.',s),
('psychodiversity','noun','From psycho- + diversity.',s),
('diversify','verb','Borrowed from Middle French diversifier, equivalent to diverse + -ify.',None),
('diverter','noun','From divert + -er.',v),
('diversicrat','noun','From diversity + -crat.',s),
('antidiversity','adj','From anti- + diversity.',s)]
roots={}
for word,pos,et,to in forms:
 z=lex[word];ref=word+'\t'+z['pos'];assert z['pos']==pos and z['etymology_text'].splitlines()[-1]==et
 ce=save(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:vert' AND json_extract(payload,'$.reference')=?",(ref,))
 assert not ce['supplementary_slots'] and ce['source_articles']==1
 scopes=[]
 for i,(l,r) in enumerate(zip(ce['slots'],z['senses'],strict=True)):
  assert l['source'][1:]==[z['line'],i,z['sha256'],r['id']] and l['glosses']==r['glosses']
  if to:assert l['status']=='documented_formation_admission_separate' and l['model']==to
  else:assert l['status']=='undecided'
  scopes.append(l['source'])
 roots[ref]=dict(source_scopes=scopes,explicit_immediate_donor=et,existing_distinct_model=to,no_new_admission=True)
 if word in ('psychodiversity','diversify','diversicrat','antidiversity'):
  assert not db.execute("SELECT id FROM "+C+" WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(word,)).fetchall()
  roots[word]=dict(roots[ref],archived_bare_comparator=True,sole_exact_frozen_carrier_article=True)
rows=[];p0=locks[:]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:];r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m));ves=save(Q,qs,(t,s));verb=save(Q,qs,(t,v))
 d2=save('stage643_exact_national_recorded_rosters_d276',qs,(t,s))
 assert d2['recorded_only'] and all(roots[k]['existing_distinct_model']==s for k in d2['proof']['range_proofs'])
 w='et11:lexeme:12479';rr,=r['documented_candidates'];floor=rr['F'][0]
 assert rr['lexeme']==w and floor==9.855304201364879 and p['status']=='coverage_recheck_required' and not p['coverage_complete']
 assert not any(r[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')) and not p['recorded_competitors']
 ep=json.loads(archs[-1]['original_rank'][t][1])['recorded_competitors']
 assert set(roots)=={z[1] for z in ep} and json.loads(archs[0]['original_rank'][t][1])['recorded_competitors']==ep
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  o=save('stage643_'+a+'_disposition',qs,(t,v)); assert o['recorded_competitors']==ep
 rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=0.0,live_edges=[],held_edges=[],new_edges=[],archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,
     positive_alternate_route_contrasts=roots,archived_initial_roster=ep,
     independent_originals=['https://www.cnrtl.fr/etymologie/diversifier']))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
