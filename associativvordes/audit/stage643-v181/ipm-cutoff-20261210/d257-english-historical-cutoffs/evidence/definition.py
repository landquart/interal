"""Exact read-only D256 archived definition pool with unresolved calibrated head."""
import hashlib,json,sqlite3,sys,math
from pathlib import Path
C=Path(sys.argv[1]); d=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def h(x):return hashlib.sha256(x).hexdigest()
def get(t,w,args):
 (x,),=d.execute(f'SELECT payload FROM {t} WHERE {w}',args);return json.loads(x),h(x.encode())
base='stage643:model:fin:en:'; old,child,defn,dfn=[base+k for k in ('prefix:limit:de','latin-pivot:definitio','latin-pivot:definitivus','latin-pivot:definitus')]
V='stage643_v181_reconciled_census';O='stage643_owner_postroot_batch_model_split'
ev,eh=get(O,'legacy_model=?',(old,)); assert ev['authority']=='user_direct_correction' and not ev['comparator_arrays_copied_to_children'] and ev['no_historical_membership_or_frequency_mutation'] and ev['exact_scope_routing']['et11:membership:4209']==child
later={v:get(O+'_history','legacy_model=? AND revision=?',(old,v)) for v in (147,165)}
assert later[147][0]['exact_scope_routing']['et11:membership:4216']==dfn and later[165][0]['exact_scope_routing']['et11:membership:4215']==defn
same={'definitional\tadj':child,'definability\tnoun':old,'definable\tadj':old,'definement\tnoun':old,'definer\tnoun':old,'predefine\tverb':old,'definitively\tadv':defn,'definitiveness\tnoun':defn}
terminal={'definability\tnoun':('define','From define + -ability.'),'definement\tnoun':('define','From define + -ment.'),'definitiveness\tnoun':('definitive','From definitive + -ness.')}
refs={}
for x in [*same,'definitionless\tadj']:
 cs,ch=get(V,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:fin' AND json_extract(payload,'$.reference')=?",(x,))
 assert not cs['supplementary_slots'] and cs['slots']
 r=dict(census_sha256=ch,native_slots=[])
 for sl in cs['slots']:
  r['native_slots'].append(dict(source=sl['source'],glosses=sl['glosses'],status=sl['status'],old_holds=sl.get('holds'),native_current_model=sl.get('model')))
 if x in same and x!='definitiveness\tnoun':
  assert cs['v181_whole_typed_model']==same[x] and all(s['status']=='documented_formation_admission_separate' and s['model']==same[x] and not s['holds'] for s in cs['slots'])
 if x in terminal:
  lemma,sentence=terminal[x]
  for sl in cs['slots']:
   q,=[p for p in sl['proofs'] if isinstance(p.get('literal'),dict) and p.get('literal',{}).get(lemma,{}).get('literal')==sentence]
   assert q['model']==same[x] and [a0['word'] for a0 in q['anchors']]==[lemma]
  r['documented_terminal_donor']=[lemma,sentence]
 if x=='definitionless\tadj':
  a,z=cs['slots'];assert cs['v181_whole_typed_model'] is None and a['source'][2]==0 and z['source'][2]==1
  assert a['model']==child and a['status']=='documented_formation_admission_separate'
  p,=[j for j in a['proofs'] if j['literal']['definition']['literal']=='From definition + -less.']
  assert p['model']==child and [q['scope'] for q in p['anchors']]==['et11:membership:4209']
  assert z['status']=='prior_exact_scope_hold' and len(z['holds'])==1 and not z['proofs']
  v=z['holds'][0]; assert v['classification']=='hold_preserve_distinct_reading_no_transfer' and v['table']=='stage643_v96_exact_fin_success_natura_and_cursus'
  vl,vh=get(v['table'],'model=? AND reference=? AND reading=?',(old,x,v['key']))
  assert vh==v['sha256']; r['prior_held_rank_or_admission_scope']=dict(source_hash=vh,prior_exact_proof=vl); r['whole_head_competition_retained']=True
 if x=='definitiveness\tnoun':assert cs['v181_whole_typed_model'] is None and len(cs['slots'])==1 and cs['slots'][0]['status']=='documented_formation_admission_separate' and not cs['slots'][0]['holds']
 refs[x]=r
R=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,child)); r,rh=get(t,'model=?',(child,))
 assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck']; assert not r['open_internal_competitors'] and not r['open_prior_competitors']
 w,=r['documented_candidates']; floor=w['F'][0];assert w['typed_frequency'] and p['documented_representative']==w['lexeme']=='et11:lexeme:4209' and p['representative_F_lower']==floor
 binding,=d.execute('select membership_id from binding where model_id=?',(child,));assert binding==('et11:membership:4209',)
 assert sorted((x,loc) for x,loc in d.execute('SELECT membership_id,model_id FROM binding WHERE membership_id IN (?,?,?,?)',('et11:membership:4208','et11:membership:4209','et11:membership:4215','et11:membership:4216')))==sorted((x,y) for x,y in [('et11:membership:4208',old),('et11:membership:4209',child),('et11:membership:4215',defn),('et11:membership:4216',dfn)])
 original=json.loads(ev['original_rank'][t][1])['recorded_competitors']
 original_rank=json.loads(ev['original_rank'][t][0]);assert set(z['lexeme'] for z in original_rank['documented_candidates'])=={f'et11:lexeme:{i}' for i in (4208,4209,4215,4216)}
 assert all(json.loads(e[0]['original_rank'][t][1])['recorded_competitors']==original for e in later.values())
 arches={}; hist=None
 for k in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
  ar,ah=get(k,'rank_table=? AND model=?',(t,old));arches[k]=ah;assert len(ar['recorded_competitors'])==11
  if hist is None:hist=ar['recorded_competitors']; src_by={z['candidate']:z['nonpoint_sources'] for z in ar['external_blocker_source_intervals']}
  else:assert hist==ar['recorded_competitors']
 assert [z for z in hist if z[0]=='external']==original
 rec,sh=get('stage643_exact_owner_route_worst_case_d194','rank_table=? AND model=?',(t,dfn)); assert rec['archive_pins']==arches and [z['edge'] for z in rec['archive_all_caps']]==hist
 rows=[]; active_olds=[]
 for z in hist:
  k,ref,f0,f=z; proof={}
  if k=='internal':
   row,ps=get('stage643_v10_exact_scope_rank_pruning','rank_table=? AND model=? AND scope=?',(t,old,ref));assert row['previous_exact_edge']==z
   a,=[q for q in rec['archive_all_caps'] if q['edge']==z];assert a['kind']=='exact_live_internal_lexical_envelope_no_admission' and a['maximum_F']==f and f<floor
   proof.update(disposition='conservatively retain archived cap below floor',V10_sha256=ps,covered_by_D194=a)
  else:
   dest=same.get(ref,old)
   g,gh=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,dest));assert z in g['recorded_competitors']
   proof.update(live_carrier=dest,live_carrier_sha256=gh,scope=refs[ref])
   if ref=='definitionless\tadj':
    proof.update(disposition='retain whole-head hypothetical competitor; frequency cap needed',source_IPM=src_by[ref],joint_BNC_UK_limit_exclusive=301**(3*floor/100))
    active_olds.append(z)
   elif dest!=child:proof.update(disposition='different exact terminal branch, comparator preserved in other live pool')
   else:assert f<floor;proof.update(disposition='already strictly below floor, live edge retained')
  rows.append(dict(edge=z,**proof))
 assert len(active_olds)==1 and len(rows)==len(hist)
 R.append(dict(model=child,rank_table=t,winner=w['lexeme'],F=w['F'],rank_hash=rh,pool_hash=ph,archive_hashes=arches,owner_event_pins={'base':eh,**{str(v):a[1] for v,a in later.items()}},D194_archived_internal_envelopes_sha256=sh,all_archived_edges=rows,only_unresolved_external_edges=active_olds,old_live_edges=p['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=R,source_links={'definitiveness':{'Webster 1828':'https://1828.mshaffer.com/d/word/definitiveness','historical Latin adjective':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n12695/'},'definition':{'historical Latin noun':'https://cld.bbaw.de/lemma/lat/definitio'}},no_membership_or_frequency_observation_changes=True),ensure_ascii=False,indent=2,sort_keys=True))
