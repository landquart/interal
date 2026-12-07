import gzip,json,hashlib,collections
from pathlib import Path
w=Path('..').resolve()
H=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
J=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
hashes={}
def rows(p):
 h=hashes.setdefault(p,H(p.read_bytes()))
 with (gzip.open(p,'rb') if p.suffix=='.gz' else p.open('rb')) as f:
  for i,b in enumerate(f,1):yield dict(file=str(p.relative_to(w)),line=i,sha256=H(b),file_sha256=h),json.loads(b)
def output(p,rr):Path(p).write_text(''.join(J(x)+'\n'for x in rr))
def f(v,l,s):return w/f'active-handoff-v{v}/{l}/{l}-{s}.jsonl.gz'
def role_base(p,l):
 b=p.get('base') or p.get('confirmed_same_scope_parent')
 if b and p.get('national_edge',p.get('literal_formation')):return (b.get('scope',b.get('id')),b.get('sense'),b)
 zz=[]
 for z in p.get('projection_refs',[]):
  if z.get('lane',l)!=l:continue
  b=z.get('base_attested_same_sense',{}).get(l)
  if b:zz.append((b['scope'],b['sense'],b));continue
  li=z.get('base_lexeme_id')
  if z.get('exact_parent_reading') and li and z.get('base_archived_lexeme_json_sha256'):
   # V37 exact parent ties lexical id to sense only if its explicit prior scope/sense exists elsewhere in the row.
   continue
 return zz[0] if len(zz)==1 else None
RRs=[];INV=[]
for lane in ('cond','less'):
 d={}
 for pt,x in rows(Path(f'{lane}-raw-prior-ledgers.jsonl').resolve()):
  r=x['row'];d[x['table'],r[0],H(r[-1])]=(pt,x)
 ev=list(rows(f(128,lane,'model-split-unassigned-comparators')))
 requested={(x.get('revision',125)-1,x['legacy_model']) for _,x in ev if isinstance(x['underlying_provenance'],list)}
 pre={};now=set(); ro={}
 for v in sorted({v for v,_ in requested}):
  for pt,r in rows(f(v,lane,'exact-recorded-competition')):
   if (v,r['model']) in requested:pre[v,r['model'],r['rank_ordinal']]=(pt,r)
 for pt,r in rows(f(128,lane,'exact-recorded-competition')):now.add((r['model'],r['ref']))
 wanted={m for _,x in ev for m in x['exact_scope_lookup']}
 for pt,r in rows(f(128,lane,'approved-lexeme-frequency-intervals')):
  for s in r['live_scopes']:
   if s['scope'] in wanted:
    assert s['scope'] not in ro;ro[s['scope']]=(pt,r,s)
 for ep,e in ev:
  old=e['legacy_model'];v=e.get('revision',125)-1;pp=e['underlying_provenance']
  if isinstance(pp,dict):
   q=pp['bare_original_comparator']
   INV.append(dict(lane=lane,legacy_model=old,source_ordinal=q['rank_ordinal'],exact_old_record=[q['kind'],q['ref'],q['old_F_upper'],q['current_F_upper']],event_locus=ep,outcome='preserve_owner_exclusion_and_separate_bare_rank_provenance',excluded_scope=pp['archived_exclusion_decision']['row']['membership_id'],certification=False))
   continue
  for i,a in enumerate(pp):
   pt,q=pre[v,old,i];assert a==[q['kind'],q['ref'],q['old_F_upper'],q['current_F_upper']]
   rec=dict(lane=lane,legacy_model=old,source_ordinal=i,exact_old_record=a,event_locus=ep,old_rank_locus=pt,
      old_pool_sha256=q['pool_sha256'],known_formative_children=sorted(set(e['exact_scope_lookup'].values())),
      no_membership_frequency_or_rank_mutation=True,certification=False)
   accepted=[]; rejected=[]
   if not q['ref']:reason='anonymous_prior_comparator_has_no_exact_identity'
   elif '\t' not in q['ref']:reason='bare_comparator_has_no_exact_POS_or_archived_scope'
   elif not q['proof_links']:reason='typed_comparator_has_no_prior_exact_reading_evidence'
   else:
    reason='existing_reading_role_not_enough_without_exact_confirmed_parent_scope'
    for p in q['proof_links']:
     raw=d.get((p['table'],old,p['source_proof_sha256']))
     if not raw:
      rejected.append(dict(reason='exact_ledger_bytes_not_available_in_extracted_tables',link=p));continue
     rp,z=raw;r=z['row']
     if z['columns'][1]!='reference' or (r[1],r[2])!=(q['ref'],p['reading_key']):
      rejected.append(dict(reason='proof_link_not_exact_typed_reading_rank_identity',link=p));continue
     body=json.loads(r[-1]);b=role_base(body,lane)
     if not b or p['classification'].startswith(('hold','conflict')):
      rejected.append(dict(reason='prior_review_no_explicit_documented_parent_scope_or_hold',link=p));continue
     sc,si,bp=b
     if sc not in e['exact_scope_lookup'] or sc not in ro:
      rejected.append(dict(reason='parent_scope_not_in_old_model_exact_move_map',link=p,scope=sc));continue
     ap,ar,x=ro[sc];child=e['exact_scope_lookup'][sc]
     if x['sense']!=si or x['model']!=child:
      rejected.append(dict(reason='live_exact_sense_or_child_mismatch',link=p,scope=sc));continue
     if (child,q['ref']) in now:
      rejected.append(dict(reason='current_rank_already_has_this_typed_reference_no_duplicate_transfer',link=p,scope=sc));continue
     rr=dict(rec,current_confirmed_parent_scope=sc,current_confirmed_parent_sense=si,current_confirmed_parent_lexeme=ar['lexeme'],
       current_confirmed_parent_locus=ap,source_exact_role_link=p,original_same_scope_proof_locus=rp,original_parent_lock=bp,
       destination_child=child,disposition='propose_child_exact_documentary_role_only_no_whole_typed_rank_promotion',
       exact_reading=p['reading_key'],candidate_cap_not_transferred=True,incumbent_scope_not_changed=True)
     accepted.append(rr)
    if accepted:
     if len({z['destination_child'] for z in accepted})>1:
      reason='exact_roles_route_to_different_children_no_whole_comparator_assignment';accepted=[]
     else:reason='one_or_more_exact_role_routes_prepared_whole_rank_row_not_promoted'
   rec.update(outcome=reason,exact_roles_proposed=len(accepted),non_transferred_witnesses=rejected)
   INV.append(rec);RRs.extend(accepted)
output('displaced-exact-role-routes.jsonl',RRs)
output('displaced-inventory.jsonl',INV)
print(len(INV),len(RRs))
print(collections.Counter((r['lane'],r['outcome']) for r in INV))
print(collections.Counter(r['destination_child'] for r in RRs))
