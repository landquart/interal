"""Read-only exact recession rank comparison with retained held senses and archived edge."""
import gzip,hashlib,json,math,sqlite3,sys
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,Bs,Ws,D245,N=map(Path,sys.argv[1:]); c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def H(b):return hashlib.sha256(b).hexdigest()
def get(t,w,args):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {w}',args); return json.loads(s),H(s.encode())
bs=load(Bs); ws=load(Ws); d245=load(D245); native=load(N)
assert ws['raw_rows']==10938989 and ws['raw_total']==2128165157 and ws['inferred_denominator']==1774340186 and ws['approved_rows']==133124
p=ws['targets']['recession_padding']; assert p['raw_count']==sum(z[2] for z in p['raw_exact'])==9509 and p['approved_count']==sum(z[1] for z in p['approved_exact'])==9247
m='stage643:model:ced:en:latin-pivot:recessio'; old='stage643:model:ced:en:prefix:back:re'
O='stage643_owner_postroot_batch_model_split'
event,eH=get(O,'legacy_model=?',(old,)); assert event['authority']=='user_direct_correction' and event['no_historical_membership_or_frequency_mutation'] and not event['comparator_arrays_copied_to_children']
assert event['exact_scope_routing']=={'et11:membership:2456':old,'et11:membership:2457':m}
for k,i,w in [(old,2456,'recede'),(m,2457,'recession')]:
 row,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where b.model_id=?',(k,))
 assert row==(f'et11:membership:{i}',f'et11:lexeme:{i}',f'et11:sense:{i}',k,w)
assert not c.execute(f'select * from {O}_history where legacy_model=?',(old,)).fetchall()
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def ff(b,u):return (math.log1p(b)+math.log1p(u))*100/(3*math.log(301))
exact={}
for w,i,counts,parts in [('prerecession',304646,1906,['pre','recession']),('recessionproof',323600,681,['recession','proof'])]:
 ref=w+'\tadj'; Q,qh=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:ced' AND json_extract(payload,'$.reference')=?",(ref,))
 a,=Q['slots']; nat,=[q for q in native if q['word']==w];sl,=nat['senses']
 assert Q['v181_whole_typed_model'] is None and Q['source_articles']==1 and not Q['supplementary_slots'] and nat['line']==i
 assert a['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',i,0,nat['sha_without_newline'],sl['id']] and a['glosses']==sl['glosses']
 assert a['status']=='prior_exact_scope_hold' and not(a['alt_of'] or a['form_of'] or a['proofs'])
 q=a['conditional_formation']; assert q['semantic_identity_and_admission_open'] and q['definition_explicitly_names_parent'] and q['model']==m and q['anchors'][0]['scope']=='et11:membership:2457'
 v,=a['v156_exact_prior_holds']; assert v['model']==old and v['scope_only'] and v['table']=='stage643_v67_exact_next_and_intervallisch_cohorts'
 # Recheck original hold as immutable evidence, not an admission.
 fields=[k[1] for k in c.execute('pragma table_info('+v['table']+')')]
 assert all(x in fields for x in ('model','reference','reading'))
 prior,pin=get(v['table'],'model=? AND reference=? AND reading=?',(old,ref,v['key']));assert pin==v['sha256']
 bk=bs[w];assert bk['raw_shell_count']==0 and not bk['spellings'] and bk['split_constituents']==parts and bk['cooccurrence_upper_token_count']==sum(min(z[1:]) for z in bk['cooccurrence_bins'])==counts
 wk=ws['targets'][w]; assert wk['raw_count']==sum(z[2] for z in wk['raw_exact']) and all(z in p['raw_exact'] for z in wk['raw_exact'])
 assert wk['raw_count']==(6 if i==304646 else 34) and not wk['approved_count']
 capB=up(counts,95796123);capW=up(p['raw_count']+p['approved_count'],1774340186)
 exact[ref]=dict(native_source=a['source'],source_census_sha256=qh,historical_hold_sha256=pin,formation_only=q['literal']['args'],hold_not_reopened=True,joined_positive_uk_rows=wk['raw_exact'],BNC_grouped_ceiling=counts,UK_broad_original_and_approved_padding=[p['raw_count'],p['approved_count']],F_upper=ff(capB,capW),BNC_upper=capB,WEB_upper=capW)
I='s642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935'
prior=d245['internal_archive_frequency_proof']; assert prior['scope']==I
intake,iH=get('intake_identity','id=?',(I,)); residual,zH=get('residual','id=?',(I,))
il=intake['lexeme_id']; assert intake['word']==residual['word']=='cedural' and not residual['model_certified'] and not c.execute('select * from binding where membership_id=?',(I,)).fetchall()
assert c.execute('select kind from ipm_scope where id=? order by kind',(I,)).fetchall()==[('admitted_unbound',),('fixed642',)]
lp,lH=get('ipm_lexeme','id=?',(il,)); fr,frH=get('stage643_frequency_replay','lexeme_id=?',(il,))
srows=c.execute('select source_id,ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? order by source_id',(il,)).fetchall()
assert len(srows)==4 and all(z[1]==0 and z[3] is None and not json.loads(z[-1])['conflicts'] for z in srows)
di={x[0]:[x[1],x[2]] for x in srows};assert [x[1] for x in di.values()]==[None,0.,0.,.055796]
U=(100+100*math.log1p(.055796)/math.log(301))/3
assert abs(U-lp['F'][1])<1e-12 and lp['F']==fr['F'] and di==lp['IPM']==fr['IPM']
int_proof=dict(scope=I,lexeme=il,word=intake['word'],intake_sha256=iH,residual_sha256=zH,ipm_scope_sha256=lH,replay_sha256=frH,
 range_F=lp['F'],verified_source_intervals=di,source_evidence_sha256={z[0]:H(z[-1].encode()) for z in srows},new_membership_or_model=False)
assert prior==int_proof
R=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p0,pH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m)); r,rH=get(t,'model=?',(m,))
 assert p0['status']=='coverage_recheck_required' and not p0['unbounded_or_overlapping_recorded_competitors'] and not p0['coverage_complete'] and not p0['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
 q,=r['documented_candidates']; floor=q['F'][0];assert q['typed_frequency'] and p0['documented_representative']==q['lexeme']=='et11:lexeme:2457' and p0['representative_F_lower']==floor==37.979769924855006
 previous=json.loads(event['original_rank'][t][1])['recorded_competitors']; orig_rank=json.loads(event['original_rank'][t][0])
 assert {z['lexeme'] for z in orig_rank['documented_candidates']}=={'et11:lexeme:2456','et11:lexeme:2457'}
 assert [z for z in orig_rank['documented_candidates'] if z['lexeme']=='et11:lexeme:2457']==[q]
 wp,wpH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,old)); archives={}; allcaps={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,ah=get(tab,'rank_table=? AND model=?',(t,old)); assert a['recorded_competitors']==previous;archives[tab]=ah
  if k=='original_cap_model': allcaps={z['candidate']:z['nonpoint_sources'] for z in a['external_blocker_source_intervals']}
 assert len(previous)==(6 if t=='stage643_model_rank' else 5)
 remaining=[];D=[]
 for z in previous:
  kind,ref,original,eff=z
  if kind=='internal':
   assert t=='stage643_model_rank' and ref==I and z==['internal',I,100.,100.] and ['internal',I,100.,lp['F'][1]] in wp['recorded_competitors']
   cap=lp['F'][1]; item=dict(archived_edge=z,effective_F=cap,comparison_status='retained internal worst case',exact_CED_scope_proof=int_proof)
  elif ref in exact:
   assert z in wp['recorded_competitors'] and z not in p0['recorded_competitors']
   before=allcaps[ref];assert before[B]==before[W]==[0,None] and all(x==[0,0.] for k,x in before.items() if 'hermit_' in k)
   e=exact[ref];cap=e['F_upper']; item=dict(archived_edge=z,effective_F=cap,comparison_status='hold preserved, measured conservative head only',new_source_IPM={**before,B:[0,e['BNC_upper']],W:[0,e['WEB_upper']]},**e)
  else:
   cs,ch=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:ced' AND json_extract(payload,'$.reference')=?",(ref,))
   assert cs['v181_whole_typed_model']==m and z in p0['recorded_competitors']
   cap=eff;item=dict(archived_edge=z,effective_F=cap,comparison_status='live exact child comparator unchanged',census_sha256=ch)
  assert cap<floor;remaining.append([ref,cap]);D.append(item)
 assert len(p0['recorded_competitors'])==3 and len(D)==len(previous)
 R.append(dict(model=m,rank_table=t,winner=q['lexeme'],F=q['F'],F_lower=floor,live_rank_sha256=rH,live_q_sha256=pH,predecessor_q_sha256=wpH,owner_event_sha256=eH,owner_original_rank_sha256=H(event['original_rank'][t][0].encode()),owner_original_pool_sha256=H(event['original_rank'][t][1].encode()),archived=archives,archived_full_comparator_roster=previous,residual_with_effective_F=remaining,source_proofs=D,maximum_possible_F=max(z[1] for z in remaining),old_live_edges=p0['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=R,source_hashes={p.name:H(p.read_bytes()) for p in (Bs,Ws,D245,N)},internal_scope_reconciled_to_same_D245_proof=int_proof,no_source_observation_or_membership_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
