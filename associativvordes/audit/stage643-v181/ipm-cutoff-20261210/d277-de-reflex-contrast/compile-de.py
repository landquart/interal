"""Read-only scoped German reflex noun carriers; no new membership or lexical statistics."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
m='stage643:model:flex:de:prefix:back:re';us='stage643:model:flex:de:latin-pivot:reflexus';io='stage643:model:flex:de:latin-pivot:reflexio'
qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks):
 q,x=get(t,w,ks);locks.append([t,w,list(ks),x]);return q
archs=[save(O,'legacy_model=? AND revision=?',(m,rev)) for rev in (126,149)]
assert all(e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children'] for e in archs)
assert archs[0]['exact_scope_routing']['et11:membership:4294']==io and archs[1]['exact_scope_routing']['et11:membership:4293']==us
for i,to in ((4293,us),(4294,io),(4296,m)):
 k=f'et11:membership:{i}'; q=save('membership','id=?',(k,))
 assert q['documented_model']==to and db.execute('SELECT model_id FROM binding WHERE membership_id=?',(k,)).fetchone()==(to,)
lex={x['word']:x for x in json.loads((d/'exact.json').read_bytes())}
assert [len(lex[w]['senses']) for w in ('Reflex','Reflexion','Beißreflex')]==[2,3,3] and all(x['pos']=='noun' for x in lex.values())
roots={}
for word in ('Beißreflex','Reflexionsgrad','Reflexionsvermögen'):
 ref=word+'\tnoun'
 ce=save(C,"json_extract(payload,'$.language')='de' AND json_extract(payload,'$.family')='et11:family:flex' AND json_extract(payload,'$.reference')=?",(ref,))
 if word=='Beißreflex':
  v=lex[word]
  assert ce['source_articles']==1 and not ce['supplementary_slots'] and len(ce['slots'])==3
  for i,(s,e) in enumerate(zip(ce['slots'],v['senses'],strict=True)):
   assert s['source'][1:4]==[408413,i,v['sha256']] and s['glosses']==e['glosses'] and s['status']=='undecided'
  roots[ref]=dict(base='German noun Reflex as physiological/reactive or figurative reaction, not the German verb reflektieren',
    frozen_native_article=v['sha256'],unaltered_scope_records=ce['slots'],
    source_urls=['https://www.duden.de/rechtschreibung/Reflex','https://www.uniklinikumgraz.at/kinderklinik/neonatologie',
      'https://www.yumpu.com/de/document/view/9442615/pflege-als-wesentlicher-bestandteil-von-unterricht-bei-schulern-mit-',
      'https://www.welt.de/politik/ausland/article113941538/Italienkenner-Blueher-Man-hat-in-Deutschland-den-Beissreflex-entwickelt.html'],
    registered_historical_carrier_comparison=us,automatic_membership_or_sense_transfer=False,
    archived_fishing_swallow_gloss_not_validated_or_modified=True,
    active_Reflex_anchor_exact_sense_is_optical_not_biting=True)
 else:
  assert ce['v181_whole_typed_model']==io and not ce['slots']
  roots[ref]=dict(base='Reflexion + linking s + Grad / Vermögen',registered_historical_carrier_comparison=io,
    source_urls=['https://www.duden.de/rechtschreibung/Reflexion','https://www.baua.de/DE/Angebote/Publikationen/Berichte/F2422.pdf?__blob=publicationFile&v=4#page=29'],
    automatic_membership_or_sense_transfer=False)
p0=locks[:]
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:];r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m));child=save(Q,qs,(t,io));uc=save(Q,qs,(t,us))
 assert not child['strict_recorded_representative'] and not uc['strict_recorded_representative']
 w='et11:lexeme:4296';rr,=r['documented_candidates'];floor=rr['F'][0]
 assert rr['lexeme']==w and floor==36.27182294037865 and p['status']=='coverage_recheck_required' and not p['coverage_complete']
 assert not r['open_prior_competitors'] and not r['open_internal_competitors']
 old=p['recorded_competitors']; held=p['unbounded_or_overlapping_recorded_competitors']; removed,=held;assert old==held and removed[1]=='Beißreflex\tnoun'
 originals=[]
 for e in archs:originals.extend(json.loads(e['original_rank'][t][1])['recorded_competitors'])
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  o=save('stage643_'+a+'_disposition',qs,(t,m));originals.extend(o['recorded_competitors'])
 assert {x[1] for x in originals if x[-1]>=floor}=={'Beißreflex\tnoun','Reflexionsgrad\tnoun'}
 assert {x[1] for x in child['recorded_competitors']}=={'Reflexionsgrad\tnoun','Reflexionsvermögen\tnoun'}
 cap=max([0.0,*[z[-1] for z in originals if z[-1]<floor]])
 guard=dict(roots[removed[1]],original_F_upper_not_a_zero=removed[-1],original_edge_preserved=removed,exact_experimental_comparison_only=True,no_scope_removed_or_admitted=True)
 rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=cap,live_edges=old,held_edges=held,new_edges=[],archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,structural_rank_only_guards=[guard],
     positive_alternate_route_contrasts=roots,archived_initial_roster=sorted({tuple(z) for z in originals},key=repr)))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
