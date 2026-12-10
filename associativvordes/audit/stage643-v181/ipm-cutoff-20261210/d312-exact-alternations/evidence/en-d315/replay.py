"""Immutable exact EN DA source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='8dcf6286d09b53e11712fbb5ecf8644cde32b178f296fb412190451240b3c875'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='db7945f5c68c05a71605d4848c7f41b56a8c7603aee2598d32ad63597755ce63'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


DA='stage643:model:da:en:latin-pivot:data'
S={
(55214,1):(DA,3402,[(55214,0)],'Original American Heritage Dictionary, Fifth Edition, headword undated explicitly distinguishes the fashion reading as its separate sense 2 and gives a classic dress example. AHD dated independently records the opposite out-of-date adjectival reading and AHD date records become old-fashioned among verbal uses. Exact native article gives un- + dated; both modern literal and fashion derivations retain the Latin data carrier already confirmed in #3402. The fashion sense is not merely unidentified date of manufacture. No broader synonym matching: distinct original literal #55214:0 preserved and separate botanical undatus #55215:0 not changed or assigned. This addresses only the narrow D302 independent fashion witness gap.',['https://ahdictionary.com/word/search.html?q=undated','https://ahdictionary.com/word/search.html?q=dated','https://ahdictionary.com/word/search.html?q=date']),
}
H={}
T='stage643_v181_reconciled_census'; V='stage643_v311_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('da',)]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if t in H:
   bl,urls=H[t];hold.append(dict(d0,blocker=bl,publisher_links=urls));continue
  cm,ix,donors,an,urls=S[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  dc,ds=cid,(55214,0)
  dp,dh=payload(T,'id=?',(dc,))
  donor,=[(u,v) for u,v in enumerate(dp['slots']) if v['source']==exact(*ds)]
  di,dd=donor
  assert dd['model']==cm and dd['status']=='documented_formation_admission_separate'
  assert q.execute('select exact_whole_slot_model from '+V+' where census_id=? and source_slot=?',(dc,di)).fetchone()==(cm,)
  d0['already_documented_donor_exact']={'census_id':dc,'census_SHA':dh,'slot':di,'source':dd['source'],'model':cm}

  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(1,0),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
