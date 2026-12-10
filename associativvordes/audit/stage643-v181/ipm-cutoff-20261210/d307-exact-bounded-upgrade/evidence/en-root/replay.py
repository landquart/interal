"""Immutable exact EN CURR/FIN/PAT/SIMIL source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='immutable_parent_with_locked_sources_and_active_rosters'
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='f5a2037ed8f19c58fb62c0adba8975d8f9801435c9d98cb19ec936d05326db98'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]

RE='stage643:model:cogn:en:latin-pivot:recognitio'
S={(1398526,0):(RE,2859,[(52464,1),(52464,2)],'U.S. International Trade Commission publication directly uses interrecognition agreement for licensing authorities to mutually recognize professional licenses. The same section independently calls the corresponding agreement mutual recognition. The frozen inter- + recognition is specific to mutual acknowledgment, distinct from cognitive matching and its frequency, but Merriam-Webster lists both uses under one Middle English/Anglo-French recognitio origin. Historical V49 bare re- comparison stays untouched; only the live documentary carrier is selected.', ['https://www.usitc.gov/publications/332/pub3198.pdf#page=173','https://www.merriam-webster.com/dictionary/recognition'])}
H={
(93942,1):('The prior GCIDE exact proof is for the noun exposition. Original admissible examples retrieved so far apply to explanatory rather than an independent adjective exact as a declaration of open information. Do not copy model from the physical exposure membership.',['https://www.gnu.org/software/gcide/']),
(275031,0):('Noah Webster directly confirms explanatory adjective, but does not choose between a separately inherited post-root carrier and a direct English exposit plus -ive formation; modern comparison with a noun is not an etymological direction. Preserve contrast with expositio noun and no active verb carrier transfer.',['https://1828.mshaffer.com/d/word/expositive']),
}
T='stage643_v181_reconciled_census'; V='stage643_v306_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('cogn','pon')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  upgrade=None
  if t==(1398526,0):
   assert ev[:2]==(None,'undecided') and ev[2]
   old=json.loads(ev[2])
   assert old['disposition']=='bounded_formation_subreading_only' and old['proposed_model']==RE and old['source']==st['source'] and old['raw_glosses']==ss['glosses']
   upgrade=h(ev[2])
  else:
   assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],prior_bounded_overlay_SHA=upgrade,native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if t in H:
   bl,urls=H[t];hold.append(dict(d0,blocker=bl,publisher_links=urls));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(1,2),wanted
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
