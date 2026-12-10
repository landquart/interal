import sqlite3,json,hashlib,sys
from pathlib import Path
src,code=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='70fcf602e58bd8f3dca46d5922677fda205d36faade1c14a283820fb90c45a5a'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
M='stage643:model:tex:de:prefix:together:con'
P='stage643_current_recorded_pool'
REF='kontextsensitiv\tadj'
floor=42.09220068539053
cap=35.97808744926319
pattern='[kc]onte(?:x|ks)tsensitiv'
codebody=code.read_text()
assert pattern in codebody and "max(1,S)" in codebody and "max(99,W)" in codebody
assert "keys(normal(w)))|set(keys(normal(v)))" in codebody and "normative upper must remain unknown" in codebody
layers=['original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS']
out={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 t,th=p(rank,'model=?',(M,))
 u,uh=p(P,'rank_table=? AND model=?',(rank,M))
 v,vh=p('stage643_exact_de_recorded_native_batch_d191','rank_table=? AND model=?',(rank,M))
 assert t['strict_representative_within_documented_and_recorded_residual_pool']==u['strict_recorded_representative']==v['winner']=='et11:lexeme:12002'
 assert u['representative_F_lower']==v['F'][0]==floor and not u['unbounded_or_overlapping_recorded_competitors'] and not u['global_certified'] and not u['coverage_complete']
 assert u['recorded_competitors']==v['original_competitors'] and v['candidate_native_uppers']=={REF:cap} and v['effective_max']==cap < floor
 f,s=u['recorded_competitors'];assert (s[1],s[3])==(REF,66.66666666666667) and f[1]=='kontextfrei\tadj' and f[3]<cap
 checks={}
 for layer in layers:
  q,qh=p('stage643_'+layer+'_disposition','rank_table=? AND model=?',(rank,M))
  assert s in q['recorded_competitors']
  checks[layer]={'SHA':qh,'historical_status':q['status'],'historical_competitor':s}
 out[rank]=dict(rank_SHA=th,pool_SHA=uh,frequency_proof_SHA=vh,historical_layers=checks)
print(json.dumps(dict(schema='interal-d288-tex-new-formation-d191-rank-impact/1',db_SHA=D,rank_projections=out,
 prior_scope='D191 covers entire normalized joined typed spelling as recorded, not selected senses and not general candidate pool completeness',
 prior_sense_exclusion=False,strict_recorded_winner='et11:lexeme:12002',floor=floor,recorded_legacy_F_upper=66.66666666666667,witnessed_tighter_F_upper=cap,
 margin=floor-cap,compiler_code_SHA=sha(code),form_pattern=pattern,sources_bounded=['approved native web paired with raw original','approved native 2018 subtitles with original lookup preimage'],
 normative_kept_unbounded=True,raw_envelope_not_replayed_here=True,
 impact='The now-documented formal rule and grammar slots preserve the exact same comparison spelling and POS and are subsets of the existing all-sense recorded spelling envelope; no reopening required for these records. Preserve ordinary narrow proof, bad slot 3, absence of admission and no global certification; any newly authenticated differently tokenized variant or genuinely new membership requires separate replay.'),
ensure_ascii=False,sort_keys=True,indent=2))
