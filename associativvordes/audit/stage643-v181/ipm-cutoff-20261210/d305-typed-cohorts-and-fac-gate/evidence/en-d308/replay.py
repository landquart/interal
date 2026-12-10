"""Immutable exact EN VERT/LOC/PEND source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='d61610e956c89efe993baeba0808f835526aded014e2c55ce60634782d4213f4'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='f333cfa05dea966975ac6eccbb47a1ffe9fa7c709327a0481f0b85c987a4474a'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


VE='stage643:model:vert:en:prefix:together:con'
LO='stage643:model:loc:en:latin-pivot:loco'
PE='stage643:model:pend:en:prefix:under:sub'
S={
(1195316,1):(VE,12474,[(30965,11),(30965,12)],'American Jewish Archives archived 1991–94 original letter quotes a convert could not unconvert (no object), explicitly in the context of seeking formal acknowledgment of resignation from his adopted faith. Thus true intransitive reversal is independently evidenced, not just classifying a never-converted person or using unconvert transitively. Exact native un- + convert, compatible intransitive religious convert donor derives from convertere/converto in same frozen source etymology; active owner #12474 is separate semantic scope and no model or frequency transfer from nominal conversio. Existing transitive #1195316:0 not repeated.', ['https://collections.americanjewisharchives.org/ms/ms0630/ms0630.010.002.pdf#page=14','https://www.ahdictionary.com/word/search.html?q=convert']),
(1161766,0):(LO,6127,[(18674,0),(18674,1)],'Published original Nevskaya chapter directly opposes static location and dynamic adlocation and defines direction approaching spatial orientation point; independent Johanson taxonomy distinguishes adlocation/de-location/trans-location around location. Frozen explicit toward ad + location is thus not inferred from spellings alone. The place noun location from Latin locatio < locare is exactly the current locus-facing loco anchor #6127, and outer technical ad- was added to that noun, not inherited from allocare or the resource allocation model. No standalone adlocation native frequency or registry change.', ['https://benjamins.com/catalog/slcs.161.19nev','https://www.academia.edu/23266520/Chapter_12_Innovations_and_archaisms_in_Siberian_Turkic_spatial_case_paradigms','https://www.benjamins.com/catalog/slcs.126.09joh','https://linguistlist.org/issues/24/833/']),
(244971,1):(PE,8809,[(50398,4)],'Native explicit re- + suspend; Collins independently defines specialized physical verb transparently as putting particles back in suspension. Native suspend exact physical donor slot 4; original geoscience authors use transitive resuspend sediments and independent publication uses intransitive hyphenated re-suspend again for sediment particles. Verbal forms/usage positively preserve the reversible suspend event from suspendere; use of noun resuspension as technical gloss does not establish a competing backformation from the separate suspensio index model. Earlier generic verb #244971:0 remains unchanged; no operational instructions or claim about index admission.', ['https://www.collinsdictionary.com/dictionary/english/resuspend','https://www.sciencedirect.com/science/article/pii/S0272771496900864','https://eartharxiv.org/repository/object/2086/download/5000/#page=6','https://www.ahdictionary.com/word/search.html?q=suspend']),
}
H={}
T='stage643_v181_reconciled_census'; V='stage643_v304_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('vert','loc','pend')]:continue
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
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(hold))==(3,0),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
