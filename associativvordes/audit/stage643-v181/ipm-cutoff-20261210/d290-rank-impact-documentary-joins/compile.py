"""Audit whether already-budgeted typed formation evidence can reopen recorded winners."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);db.execute('pragma query_only=ON')
V='stage643_v289_effective_scope_formation'
M='stage643:model:'
R=('stage643_model_rank','stage643_working_rank')
Q='stage643_current_recorded_pool'; kq='rank_table=? AND model=?'
CRED=M+'cred:en:latin-pivot:credibilis'
TEX=M+'tex:de:prefix:together:con'
PON=M+'pon:de:latin-pivot:componens'
DA=M+'da:de:latin-pivot:data'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),H(x)
def lock(t,w,args):
 _,h=get(t,w,args);return [t,w,list(args),h]
def need(v):
 if not v:raise ValueError('incomplete or inconsistent active/source exact scope')
def replay(p,*args):
 return json.loads(subprocess.check_output([sys.executable,str(p),*map(str,args)]))
cred=replay(d/'credibility.py',src,V)
tex=replay(d/'evidence'/'tex'/'replay.py',src,d/'evidence'/'tex'/'original-compiler.py')
need(cred['computed_scope_only'] and tex['witnessed_tighter_F_upper']<tex['floor'] and not tex['prior_sense_exclusion'])
EN=replay(d/'evidence'/'en'/'replay.py',src)
need(not any(EN[k] for k in ('global_certified','member_changes','rank_changes','source_interval_changes')))
ENROWS={(j['rank_table'],j['model'],j['exact_reference']):j for j in EN['records']}
need(len(ENROWS)==6)
def exact_now(md,rt,ref):
 if md==CRED:
  j,=[a for a in cred['rows'] if a['projection']==rt];return j['old_full_head_bound_F'],dict(basis='exact_d282_typed_and_bare_joined_all_senses',prior_proof=j,prior_locks=[lock('stage643_exact_national_recorded_rosters_d282',kq,(rt,md))])
 if md==TEX:
  tb='stage643_exact_de_recorded_native_batch_d191';j,jh=get(tb,kq,(rt,md))
  need(tex['rank_projections'][rt]['frequency_proof_SHA']==jh)
  if ref=='kontextsensitiv\tadj':
   f=j['candidate_native_uppers'][ref];need(f==tex['witnessed_tighter_F_upper'])
   return f,dict(basis='numeric_d191_whole_normalized_spelling_NOT_sense_exclusion',prior_proof=tex['rank_projections'][rt],prior_locks=[lock(tb,kq,(rt,md))])
  f,=[z[-1] for z in j['original_competitors'] if z[1]==ref]
  return f,dict(basis='existing_tagged_kontextfrei_numeric_cap_at_d191',prior_competitor=zref(j['original_competitors'],ref),prior_locks=[lock(tb,kq,(rt,md))])
 if md==PON:
  tb='stage643_exact_de_recorded_with_native_d195';j,jh=get(tb,kq,(rt,md))
  w,=[a for a in j['archive_all_caps'] if a['edge'][1]==ref]
  need(w['kind']=='pinned_historical_cap' and w['maximum_F']==w['edge'][-1] and j['winner']=='et11:lexeme:9153')
  return w['maximum_F'],dict(basis='numeric_D195_Hauptkomponente_while_Komposition_is_separate',prior_competitor=w,prior_locks=[lock(tb,kq,(rt,md))])
 if md==DA:
  tb='stage643_original_cap_model_disposition';j,_=get(tb,kq,(rt,md));need(j['language']=='de')
  w=zref(j['recorded_competitors'],ref)
  return w[-1],dict(basis='original_typed_whole_head_cap_preserves_reading_subsets',prior_competitor=w,prior_locks=[lock(tb,kq,(rt,md))])
 j=ENROWS.get((rt,md,ref))
 if j:
  tb=j['archival_comparison_table']; ck=lock(tb,kq,(rt,md))
  need(ck[3]==j['archival_comparison_SHA'])
  need(float(j['subtitles_stress_upper_F'])<float(j['incumbent_F_lower']))
  return max(float(j['subtitles_stress_upper_F']),float(j['old_exact_upper_F'])),dict(basis='full_prior_child_comparison_and_independent_positive_HeRMIT_physical_token_stress',prior_proof=j,prior_locks=[ck])
 return None,None
def zref(ar,ref):
 a,=[v for v in ar if v[1]==ref];return a
rows=[];tally={}
for cid,slot,ref,p,o,m,s in db.execute(f'SELECT * FROM "{V}" WHERE development_overlay IS NOT NULL ORDER BY census_id,source_slot'):
 x=json.loads(o);need(x['reference']==ref and x['proposed_model'])
 md=x['proposed_model']
 for rt in R:
  q,qh=get(Q,kq,(rt,md));r,rh=get(rt,'model=?',(md,));need(r['language']==x['language'] and q['language']==x['language'])
  cur=q['strict_recorded_representative']; floor=q['representative_F_lower']
  need(cur==r['strict_representative_within_documented_and_recorded_residual_pool'] and not r['global_certified'] and not q['global_certified'])
  if cur is None:
   stat='recorded_leader_already_open_no_new_claim'
   cap=None;detail=None
  else:
   cap,detail=exact_now(md,rt,ref)
   stat='strict_documented_whole_head_ceiling_below_scoped_floor' if cap is not None and cap<floor else 'independent_cap_required_for_documentary_overlay'
  tally[stat]=1+tally.get(stat,0)
  rows.append(dict(census_id=cid,source_slot=slot,reference=ref,source_scope=x['source'],documentary_overlay_sha256=H(o),model=md,rank_table=rt,
   typed_live_edges=[z for z in q['recorded_competitors'] if z[1]==ref],existing_representative=cur,existing_floor_F=floor,
   exact_source_bound_F=cap,proof=detail,disposition=stat,recorded_pool_sha256=qh,rank_sha256=rh,global_certified=False,
   membership_admitted=False,frequency_changed=False,no_top5_counterfactual_acceptance_asserted=True))
need(len(rows)==102 and tally=={'recorded_leader_already_open_no_new_claim':76,'strict_documented_whole_head_ceiling_below_scoped_floor':26})
print(json.dumps(dict(records=rows,tally=tally,existing_rank_unchanged=True,complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
