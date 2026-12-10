"""Separate exact evacuee carrier from independent verbal/noun-out-branches."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
v='stage643:model:vac:en:prefix:out:ex';n='stage643:model:vac:en:latin-pivot:evacuatio';m='stage643:model:vac:en:french-pivot:evacue-nominalization'
qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks):
 q,x=get(t,w,ks);locks.append([t,w,list(ks),x]);return q
archs=[save(O,'legacy_model=? AND revision=?',(v,rev)) for rev in (127,159)]
assert all(e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children'] for e in archs)
assert archs[0]['exact_scope_routing']['et11:membership:12301']==n and archs[1]['exact_scope_routing']['et11:membership:12304']==m
for i,to in ((12300,v),(12301,n),(12304,m)):
 k=f'et11:membership:{i}'; q=save('membership','id=?',(k,))
 assert q['documented_model']==to and db.execute('SELECT model_id FROM binding WHERE membership_id=?',(k,)).fetchone()==(to,)
lex={x['word']:x for x in json.loads((d/'vac.json').read_bytes())}
assert all(len(z['senses'])==1 for z in lex.values()) and 'From French évacué' in lex['evacuee']['etymology_text']
roots={}
for word,to in [('self-evacuate',v),('self-evacuation',n)]:
 z=lex[word];ref=word+'\t'+z['pos'];s0,=z['senses']
 ce=save(C,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:vac' AND json_extract(payload,'$.reference')=?",(ref,))
 s,=ce['slots'];assert not ce['supplementary_slots'] and ce['source_articles']==1
 assert s['source'][1:]==[z['line'],0,z['sha256'],s0['id']] and s['glosses']==s0['glosses']
 assert s['status']=='documented_formation_admission_separate' and s['model']==to and not s['holds']
 assert z['etymology_text'].splitlines()[-1]==f"From self- + {word[5:]}."
 roots[ref]=dict(source_scope=s['source'],explicit_immediate_donor=word[5:],existing_distinct_model=to,no_new_admission=True)
 if word=='self-evacuation':
  assert not db.execute("SELECT id FROM "+C+" WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(word,)).fetchall()
  roots[word]=dict(roots[ref],archived_bare_comparator=True,sole_exact_frozen_noun_scope=True)
rows=[];p0=locks[:]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:];r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m)); noun=save(Q,qs,(t,n)); verb=save(Q,qs,(t,v))
 assert {e[1] for e in noun['recorded_competitors']}=={'self-evacuation\tnoun'} and {e[1] for e in verb['recorded_competitors']}=={'self-evacuate\tverb','self-evacuation'}
 w='et11:lexeme:12304';rr,=r['documented_candidates'];floor=rr['F'][0]
 assert rr['lexeme']==w and floor==10.70790452643843 and p['status']=='coverage_recheck_required' and not p['coverage_complete']
 assert not any(r[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')) and not p['recorded_competitors']
 ep=json.loads(archs[-1]['original_rank'][t][1])['recorded_competitors']
 assert set(roots)=={z[1] for z in ep} and json.loads(archs[0]['original_rank'][t][1])['recorded_competitors']==ep
 g=save('stage643_v76_exact_bakwit_rank_guards',qs,(t,v)); assert g['pure_rank_only'] and not g['global_certified']
 remaining=g['exact_removed_comparison_rows'];assert remaining==[['external','bakwit\tnoun',66.66666666666667,66.66666666666667]]
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  o=save('stage643_'+a+'_disposition',qs,(t,v)); assert o['recorded_competitors']==remaining+ep
 rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=0.0,live_edges=[],held_edges=[],new_edges=[],archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,
     positive_alternate_route_contrasts=roots,archived_initial_roster=ep,existing_v76_distinct_bakwit_guard=g,
     independent_originals=['https://www.oxfordlearnersdictionaries.com/definition/english/evacuee','https://www.fema.gov/sites/default/files/2020-07/fema_DRRA-1209-planning-considerations-evacuation-shelter-in-place_guide.pdf#page=12']))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
