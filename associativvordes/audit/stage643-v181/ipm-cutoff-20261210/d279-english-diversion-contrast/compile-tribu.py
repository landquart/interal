"""Exact native derivation contrasts against inherited ATTRIBUTIO, preserved owner holds."""
import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
v='stage643:model:tribu:en:prefix:direction:ad';m='stage643:model:tribu:en:latin-pivot:attributio'; ive='stage643:model:tribu:en:native-suffix:adjectival:-ive'
qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks):
 q,x=get(t,w,ks);locks.append([t,w,list(ks),x]);return q
arch=save(O,'legacy_model=? AND revision=?',(v,127))
assert arch['authority']=='user_direct_correction' and not arch['comparator_arrays_copied_to_children']
lex={(x['word'],x['pos']):x for x in json.loads(gzip.decompress((d/'tribu.json.gz').read_bytes()))}
assert 'from Latin attributio.' in lex['attribution','noun']['etymology_text']
assert all('Borrowed from Latin attributus.' in lex['attribute',pos]['etymology_text'] for pos in ('noun','verb'))
forms=[
('attributer','noun','From attribute + -er.',False),
('attributable','adj','From attribute + -able.',False),
('attributively','adv','From attributive + -ly.',True),
('attributiveness','noun','From attributive + -ness.',True),
('attributeness','noun','From attribute + -ness.',False),
('misattribute','verb','From mis- + attribute.',False)]
roots={}
for word,pos,et,to in forms:
 z=lex[word,pos];ref=word+'\t'+z['pos'];assert z['pos']==pos and z['etymology_text'].splitlines()[-1]==et
 ce=save(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:tribu' AND json_extract(payload,'$.reference')=?",(ref,))
 assert not ce['supplementary_slots'] and ce['source_articles']==1
 scopes=[]
 for i,(l,r) in enumerate(zip(ce['slots'],z['senses'],strict=True)):
  assert l['source'][1:]==[z['line'],i,z['sha256'],r['id']] and l['glosses']==r['glosses']
  if to:assert l['status']=='documented_formation_admission_separate' and l['model']==ive
  else:assert l['status'] in ('undecided','prior_exact_scope_hold')
  for hh in l['holds']:
   hhrow,hhash=get(hh['table'],'model=? AND reference=? AND reading=?',(hh['model'],ref,hh['key']))
   assert hhash==hh['sha256'] and not hhrow['membership_admitted'];save(hh['table'],'model=? AND reference=? AND reading=?',(hh['model'],ref,hh['key']))
  scopes.append(dict(source=l['source'],previous_status=l['status'],old_holds=l['holds']))
 roots[ref]=dict(source_scopes=scopes,explicit_immediate_donor=et,existing_distinct_model=ive if to else None,no_new_admission=True)
rows=[];p0=locks[:]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:];r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m));ivep=save(Q,qs,(t,ive))
 rr,=r['documented_candidates'];w=rr['lexeme'];floor=rr['F'][0]
 k=w.rsplit(':',1)[-1];assert arch['exact_scope_routing'][f'et11:membership:{k}']==m
 save('membership','id=?',(f'et11:membership:{k}',))
 assert floor>0 and p['status']=='coverage_recheck_required' and not p['coverage_complete']
 assert not any(r[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')) and not p['recorded_competitors']
 ep=json.loads(arch['original_rank'][t][1])['recorded_competitors']
 assert set(roots)=={z[1] for z in ep}
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  o=save('stage643_'+a+'_disposition',qs,(t,v)); assert o['recorded_competitors']==ep
 rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=0.0,live_edges=[],held_edges=[],new_edges=[],archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,
     positive_alternate_route_contrasts=roots,archived_initial_roster=ep,
     independent_originals=['https://www.cnrtl.fr/definition/Attribut','https://www.cnrtl.fr/definition/attribution','https://www.cnrtl.fr/etymologie/attribuable']))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
