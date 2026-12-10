"""Exact bare aliases, each with a sole frozen reading on the inherited attentio branch."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'; C='stage643_v181_reconciled_census'
V27='stage643_v27_exact_graph_and_technical_native_roles'
m='stage643:model:tend:en:prefix:direction:ad';dest='stage643:model:tend:en:latin-pivot:attentio'
refs=['cross-attention','meta-attention'];qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks,h=None):
 q,x=get(t,w,ks);assert h is None or h==x
 locks.append([t,w,list(ks),x]);return q
exact={}
e=save(O,'legacy_model=? AND revision=?',(m,147))
assert e['authority']=='user_direct_correction' and e['exact_scope_routing']['et11:membership:11852']==m and not e['comparator_arrays_copied_to_children']
for bare in refs:
  ref=bare+'\tnoun';z,=[x for x in json.loads((d/'exact-attention.json').read_bytes()) if x['word']==bare]
  cond="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:tend' AND json_extract(payload,'$.reference')=?"
  ce=save(C,cond,(ref,))
  assert not ce['supplementary_slots'] and len(ce['slots'])==len(z['senses'])==1 and ce['source_articles']==1
  assert z['pos']=='noun' and z['etymology_text']==('From '+bare.split('-')[0]+'- + attention.')
  slot,=ce['slots'];sens,=z['senses']
  assert slot['source'][1:]==[z['line'],0,z['sha256'],sens['id']] and slot['glosses']==sens['glosses']
  assert slot['status']=='documented_formation_admission_separate' and slot['model']==dest and not slot['holds']
  a0,=slot['proofs'];pr=a0['prior'];assert pr['table']==V27
  v27=save(V27,'model=? AND reference=? AND reading=?',(m,ref,pr['key']),pr['sha256'])
  assert [v27['source'][k] for k in ('sha256','line','slot','raw_sha256')]+[v27['sense_id']]==slot['source'] and v27['classification']=='reviewed_historical_graph_native_base_for_exact_reading'
  an,=a0['anchors'];assert an['scope']=='et11:membership:11851' and an['model']==dest
  row,=db.execute('SELECT model_id FROM binding WHERE membership_id=?',(an['scope'],)).fetchall();assert row==(dest,)
  # Full original frozen head records prove no POS or reading alternatives. V181 typed keys and original bare copies coexist in archives only.
  assert not db.execute("SELECT id FROM "+C+" WHERE json_extract(payload,'$.reference')=? AND json_extract(payload,'$.language')='en'",(bare,)).fetchall()
  exact[bare]=dict(typed_ref=ref,census_source=slot['source'],lexical_forms=z['forms'],destination=dest,
    historical_native_role_record_sha256=pr['sha256'],gloss=slot['glosses'],no_scope_removed_or_admitted=True)
p0=locks[:]
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:]
 r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m));child=save(Q,qs,(t,dest));c=save(t,'model=?',(dest,))
 assert {z[1] for z in child['recorded_competitors']}=={x['typed_ref'] for x in exact.values()} and not child['strict_recorded_representative']
 assert c['documented_representative']=='et11:lexeme:11851'
 old=p['recorded_competitors'];held=p['unbounded_or_overlapping_recorded_competitors']; assert [z[1] for z in held]==refs
 floor=p['representative_F_lower'];w='et11:lexeme:11852'
 rr,=r['documented_candidates']; assert rr['typed_frequency'] and rr['lexeme']==w and floor==rr['F'][0]==76.64780485151113
 assert not r['open_prior_competitors'] and not r['open_internal_competitors']
 ep=json.loads(e['original_rank'][t][1])['recorded_competitors']
 arch={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tb='stage643_'+k+'_disposition'
  ar=save(tb,qs,(t,m))['recorded_competitors'];assert ar==ep+[['internal','et11:membership:11844',20.92693266183421,20.92693266183421]]
  arch[tb]=ar
 for z in held:
  assert z in ep and ['external',exact[z[1]]['typed_ref'],z[2],z[3]] in ep
 low=[z for z in ep if z[1] not in {*refs,*[x['typed_ref'] for x in exact.values()]}]+[z for z in old if z not in held]
 cap=max(z[-1] for z in low);assert cap<floor
 new=[z for z in old if z not in held]
 guards=[dict(exact[z[1]],original_F_upper_not_a_zero=z[-1],original_edge_preserved=z,exact_experimental_comparison_only=True) for z in held]
 rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=cap,live_edges=old,held_edges=held,new_edges=new,archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,
     structural_rank_only_guards=guards,positive_alternate_route_contrasts=exact,archived_initial_roster=ep, archived_original_extra_internal=['et11:membership:11844',20.92693266183421]))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
