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
assert sha(np)=='2aa481f55f6cc8232303441144f4c9e3b1cbd93a115da1ebe4e63f5db04b9066'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]

RN='stage643:model:ren:en:latin-pivot:renalis'
TN='stage643:model:tend:en:latin-pivot:intentio'
S={
(91611,0):(RN,13193,[(84042,0)],'Collins explicitly records nor- + adrenaline and gives norepinephrine as the US variant. IUPAC indexes the same headword. The added prefix belongs to the later English compound; the existing English adrenaline membership is the exact donor, preserving its documented -alis family formative. Neither route shares an IPM observation.', ['https://www.collinsdictionary.com/dictionary/english/noradrenaline','https://goldbook.iupac.org/terms/view/11020']),
(370044,0):(TN,11857,[(49346,0),(46969,0)],'The frozen article explicitly forms the adjective with non- + intentional. Published prose contrasts the exact nonintentional actions against intentional actions. Oxford accounts for the French / medieval Latin adjective paths, both preserving intentio. Existing intentional anchor fixes that formative. Does not conflate distinct philosophical noun usages or carry frequency.', ['https://pmc.ncbi.nlm.nih.gov/articles/PMC10213007/','https://www.oxfordlearnersdictionaries.co.uk/us/definition/english/intentional']),
}
CU=['https://ahdictionary.com/word/search.html?q=circumvention','https://www.1828.mshaffer.com/d/word/circumvention','https://cld.bbaw.de/lemma/lat/circumvenio']
RE=['https://www.collinsdictionary.com/dictionary/english/reinvent']
H={
(27200,0):('Evasion is documented but Latin circumventio (-tio) is not the active verb-only circumvenire anchor. No current nominal model for this donor; do not merge on circum- alone.',CU),
(27200,1):('The original 1828 Webster documents deception or fraud as a distinct exact sense. Still requires the nominal circumventio formative rather than unmodified around-prefix registry model.',CU),
(222988,0):('Reinvent process is published. Native re- + invention vs a deverbal nominative to reinvent differ in order of formation. No unqualified transfer until both are tested against the active inventio and simple in- models.',RE),
(222988,1):('The exact condition/result reading is not resolved by general attestation of the noun after an example of its process. Both donor hypotheses retain separate status.',RE),
(175979,1):('APA documents a state or relationship but not the independent countable lexical reading something that is codependent. Native donor dependency is not unambiguously the exact dependence-model nominal when a dependent -cy route is also published. No active-key transfer.', ['https://dictionary.apa.org/codependency','https://dictionary.cambridge.org/us/dictionary/english/codependency']),
(89030,0):('Frozen nominal analysis is Middle English encresing / increase + nominal -ing, separate from the participial article. The bare in- verb is not evidence that the immediately following nominal formative shares the exact registered path. Await dated source and model authority.', []),
}
T='stage643_v181_reconciled_census'; V='stage643_v302_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];wanted=set(S)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('ren','tend','ven','pend','cresc')]:continue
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
assert not wanted and (len(out),len(hold))==(2,6),wanted
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
