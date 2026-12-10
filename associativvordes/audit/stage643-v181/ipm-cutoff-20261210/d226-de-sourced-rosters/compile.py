"""Reconcile earlier recorded German rival proofs with three now-positive D225 floors."""
import hashlib, json, sqlite3, sys
from pathlib import Path
here=Path(__file__).resolve().parent
def h(s):return hashlib.sha256(s.encode()).hexdigest()
raw=(here/'locks.json').read_text();assert h(raw)=='7fe46f65e13177af643bcdb205f84f07dc93da29fcab883f4ee0697c72581247'
mode=sys.argv[2] if len(sys.argv)>2 else 'typed'
assert mode in ('typed','preflight')
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')
B='stage643_owner_postroot_batch_model_split'
E='stage643_owner_postroot_batch_scope_route'
P='stage643_current_recorded_pool'
S='de/dlexdb.lemma.cleaned_ipm6.json'
L='stage643_exact_de_dlex_lexical_lowers_d225'
H=('residual','direct_model_review','direct_preferred_model','stage643_v181_reconciled_census','stage643_v181_exact_donor_and_scope_proofs','stage643_v181_comparison_routes')
PROOF='895e159d2863c1186d88dae57ea0354a97de9839728e2a4a19b9b4d3b7e5c4a3'
def q(c,sql,a=()): return c.execute(sql,a).fetchall()
def cell(c,t,k,*args):
 (r,),=q(c,f'SELECT payload FROM {t} WHERE {k}',args);return r
def pair(c,t,m):return cell(c,t,'model=?',m),cell(c,P,'rank_table=? AND model=?',t,m)
def sortedj(x):return sorted(x,key=lambda y:json.dumps(y,ensure_ascii=False,sort_keys=True))
D={
 'reg':('Direktive','quality:-iv / learned directivus','https://www.duden.de/rechtschreibung/Direktive',
  'Six archive edges: direkt compounds use directly/directus; Direktor compounds use director. Neither is formed from the distinct directive or -iv model.'),
 'port':('Transporteur','agent:-eur / french-pivot:transporteur','https://www.duden.de/rechtschreibung/Transporteur',
  'All eight edges use Transport or transportieren. The latter is borrowed from French verbal transporter, not French agent transporteur; the German -ier- in Transportierer independently demonstrates the verb path.'),
 'struct':('Rekonstruktion','action nominalization -tion / French reconstruction','https://www.duden.de/rechtschreibung/Rekonstruktion',
  'All four positively documented Konstruktion/constructio compounds bypass French reconstruction, which contains the re- event. Their four typed references remain in constructio; the lower-case bare references remain in the old model.')}
def prove(c,cfg):
 old,target=cfg['old'],cfg['target']; kind=target.split(':')[2]
 word,first,url,reason=D[kind]; scope,w=cfg['member'],cfg['lexeme']; mode_typed=mode=='typed'
 prev=cfg['prior_winner'];ledger=cfg['prior_ledger']
 events=[(None,r) for r, in q(c,f'SELECT payload FROM {B} WHERE legacy_model=?',(old,))]+q(c,f'SELECT revision,payload FROM {B}_history WHERE legacy_model=? ORDER BY revision',(old,))
 assert [[rv,h(x)] for rv,x in events]==cfg['event_pins']
 status={}; ids={}; snapshots={t:[] for t in T}
 for rv,v in events:
  j=json.loads(v); rt,ori,mov=(j[k] for k in ('exact_scope_routing','original_admitted_binding_locks','exact_owner_rows'))
  assert j['authority']=='user_direct_correction' and j['legacy_model_survives'] and j['no_historical_membership_or_frequency_mutation'] and not j['comparator_arrays_copied_to_children'] and not j['suspended_scope_locks_kept_on_legacy'] and not j['strict_or_global_certification_preserved']
  assert rt.keys()==ori.keys()==j['original_membership_payloads'].keys() and set(mov)=={k for k in ori if rt[k]!=old}
  if status:assert set(rt)=={s for s,m in status.items() if m==old}
  for s,x in ori.items():
   o=json.loads(j['original_membership_payloads'][s]);z=(x['lexeme'],x['sense'],x['word'])
   assert (o['lexeme'],o['sense'],o['word'])==z and (s not in ids or ids[s]==z)
   ids[s]=z
   if s in mov:
    m=rt[s]; where='scope=? AND legacy_model=? AND child_model=?'
    p=cell(c,E if rv is None else E+'_history',where if rv is None else 'revision=? AND '+where,*((s,old,m) if rv is None else (rv,s,old,m)))
    a=json.loads(p)
    assert h(p)==cfg['moves'][s] and a['exact_owner_row']==mov[s] and a['packet_sha256']==j['packet_sha256'] and a.get('revision')==rv
    assert not q(c,'SELECT 1 FROM stage643_owner_postroot_scope_route_supersessions WHERE scope=?',(s,))
  for t in T:
   r,p=map(json.loads,j['original_rank'][t])
   assert r['model']==p['model']==old and {x['lexeme'] for x in r['documented_candidates']}=={ids[s][0] for s in ori}
   assert r['open_internal_competitors']==r['open_prior_competitors']==[]
   assert all(x in [v[1:3] for v in p['recorded_competitors']] for x in r['open_external_competitors'])
   snapshots[t].append(p['recorded_competitors'])
  status.update(rt)
 assert status==cfg['status']
 for s,m in status.items():
  bp,=q(c,'select b.model_id,m.lexeme_id,m.sense_id,i.word from binding b join membership m on m.id=b.membership_id join lexical_identity i on i.id=m.lexeme_id where b.membership_id=?',(s,))
  assert bp==(m,*ids[s]) and h(cell(c,'membership','id=?',s))==cfg['membership_pins'][s]
  assert not q(c,'select 1 from suspended_experimental_binding where model_id=? OR scope=?',(m,s))
 for m in set(status.values()):
  assert {x for x, in q(c,'SELECT membership_id FROM binding WHERE model_id=?',(m,))}=={s for s,v in status.items() if v==m}
  assert h(cell(c,'model','id=?',m))==(cfg['typed_model_pin'] if mode_typed and m==target else cfg['model_pins'][m])
 for t in H:assert not q(c,f"SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1",('"'+target+'"',))
 assert not q(c,f'SELECT 1 FROM {A[0]} WHERE model=?',(target,))
 m=json.loads(cell(c,'membership','id=?',scope))
 assert m['first_postroot_formative']==first and m['word']==word and m['documented_model']==target
 f,=q(c,'select F_lower,F_upper,typed_frequency from binding where membership_id=?',(scope,))
 lo,hi,typed=f
 if mode_typed:
  p=cell(c,L,'lexeme_id=? AND source_id=?',w,S); z=json.loads(p)
  assert h(p)==cfg['typed_ledger_pin'] and z['no_rank_promotion'] and z['evidence']['proof_sha256']==PROOF
  assert z['record']['new_F']==[lo,hi] and z['record']['scope']==scope and z['record']['live_membership_sha256']==cfg['membership_pins'][scope]
  assert z['record']['lexical_point_IPM'] is None and not z['evidence']['sense_IPM_certified'] and hi>lo>0 and typed==1
 else: assert lo==0 and typed==0
 mraw=cell(c,'model','id=?',target);md=json.loads(mraw)
 assert md['conditional_representative'] is None and md['working_representative'] is None and not md['unassigned_intake_competitors'] and md['proof']['open_competitors']==[]
 records=[]
 for t in T:
  pk=cell(c,ledger,'rank_table=? AND model=?',t,prev); prior=json.loads(pk)
  assert h(pk)==cfg['prior_evidence_pins'][t] and prior['predecessor']==old and prior['model']==prev
  a=prior['archive_routing']; allold=sortedj([v['original'] for v in a.values()])
  assert all(sortedj(oldp)==allold for oldp in snapshots[t])
  for archive in A:
   ap=cell(c,archive,'rank_table=? AND model=?',t,old); aj=json.loads(ap)
   assert h(ap)==cfg['archive_pins'][t][archive] and h(ap)==prior['archive_pins'][archive]
   assert sortedj(aj['recorded_competitors'])==allold and aj['model']==old and not aj['global_certified']
  referenced={m for m in set(status.values()) if m!=target and m!=prev}
  observed=[]
  for m in {*referenced,prev}:
   rr,pp=pair(c,t,m);z=json.loads(pp)
   assert [h(rr),h(pp)]==cfg['rank_pins'][t][m]
   observed.extend(z['recorded_competitors'])
  assert sortedj(observed)==allold
  for x in allold:
   v=a[x[1]]['route']; d=v['separate_destination']
   assert v['route']=='recorded_model_only_derivation_contrast' and d in referenced and d!=target
   assert v['independent_witness'] or v['source_lexical_rows']
   if kind=='reg':
    assert d==('stage643:model:reg:de:latin-pivot:director' if x[1].split('\t')[0].endswith('direktor') else old)
   elif kind=='port':assert d==old
   else:assert d=='stage643:model:struct:de:latin-pivot:constructio'
   if kind!='struct' or '\t' in x[1]:assert x in json.loads(pair(c,t,d)[1])['recorded_competitors']
   else:assert x in json.loads(pair(c,t,old)[1])['recorded_competitors']
  rr,pp=pair(c,t,target); r,p=map(json.loads,(rr,pp))
  assert [h(rr),h(pp)]==(cfg['typed_rank_pins'][t] if mode_typed else cfg['rank_pins'][t][target])
  assert all(not x['global_certified'] and not x['coverage_complete'] for x in (r,p))
  assert r['open_internal_competitors']==r['open_external_competitors']==r['open_prior_competitors']==p['recorded_competitors']==p['unbounded_or_overlapping_recorded_competitors']==[]
  assert r['new_or_changed_model_competitor_coverage_requires_recheck'] and r['strict_representative_within_documented_and_recorded_residual_pool'] is None and p['strict_recorded_representative'] is None
  assert r['documented_representative']==p['documented_representative']==w and r['frequency_bounds']==[lo,hi] and p['representative_F_lower']==lo
  assert r['documented_candidates']==[dict(F=[lo,hi],lexeme=w,word=word,typed_frequency=bool(typed))]
  records.append(dict(rank_table=t,model=target,winner=w,F=[lo,hi],maximum_possible_F=0.0,documented_rival_upper={},exact_scopes={scope:ids[scope]},
    model_payload_sha256=h(mraw),rank_payload_sha256=h(rr),current_recorded_pool_sha256=h(pp),predecessor=old,archive_pins=cfg['archive_pins'][t],
    exact_prior_validated_comparator_ledger=dict(table=ledger,model=prev,payload_sha256=h(pk)),archive_routing=a,retained_comparator_count=len(allold),
    owner_event_locks=cfg['event_pins'],owner_move_hashes=cfg['moves'],formation_contrast=reason,dictionary=url,typed_floor_receipt=cfg['typed_ledger_pin'] if mode_typed else None))
 return records
with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
 c.execute('PRAGMA query_only=ON')
 proof=[r for cfg in json.loads(raw) for r in prove(c,cfg)]
 assert len(proof)==6 and len({r['model'] for r in proof})==3
 out=dict(models=proof if mode=='typed' else [],conditional_rosters=proof if mode=='preflight' else [],global_certified=False,scope="complete historical and live recorded comparisons; no changes to admission or source frequencies")
 print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
