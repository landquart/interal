"""Immutable exact EN STRUCT/LOC/SAL/TEN/PAN source joins, never admission or rank decisions."""
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s: return hashlib.file_digest(s,'sha256').hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
pin='4ec3a7dcf8f99ffc2a9ee29aab5bee7781233109460070b2f041411d29990cc8'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
def payload(t,w,a):
 (x,),=q.execute('select payload from '+t+' where '+w,a).fetchall()
 return json.loads(x),h(x)
np=d/'native.json'
assert sha(np)=='cd8508f4d7e7aacb11ca37d5314c3f0c460c4a1a2166cb738eae98204a5f2fdc'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]


SU='stage643:model:struct:en:prefix:together:con'
LO='stage643:model:loc:en:latin-pivot:localis'
CW='https://www.ahdictionary.com/word/search.html?q=cellar'
S={
 (50236,0):(SU,11274,[(43932,0),(43932,1),(50235,0)],'Frozen native independently records distinct adjectival man-made and verbal participle rows. Primary linguists explicitly contrast naturally developed and deliberately invented/constructed objects, and use construct the language in the same paper. Original Jespersen contrasts artificial/natural features within a constructed language. Collocations corroborate productive lexical adjective; no grammatical inflection promoted as separate marked result. Direct verb and active construct noun both document Latin constructus after con+struo; later English participial adjective is not Latin constructio or constructivus.', ['https://doi.org/10.1146/annurev-linguistics-030421-064707','https://www.interlanguages.net/nature-art2.html','https://www.collinsdictionary.com/de/worterbuch/english/constructed-language','https://www.ahdictionary.com/word/search.html?q=construct']),
}
A={
 (242385,0):(LO,6133,[(10381,0)],'Original Cambridge directly cross-references UK localise to localize, and notes UK uses localise. Frozen exact row independently states only spelling equivalence. Same active local + -ize/-ise spelling variant in native; attach documentary alias of an existing head only. Do not copy all localize senses or IPM, add a new unique derivative/model or treat this as new membership eligibility.', ['https://dictionary.cambridge.org/dictionary/english/localise','https://dictionary.cambridge.org/dictionary/english/localize']),
}
X={
 (90681,1):('The wine collection is a semantic extension of the storeroom (not the vessel for salt); original critic catalogues and reduces his cellar as bottles rather than cataloguing a room. Both foundational dictionaries give celer < cellarium < cella and native exact article pins branch; do not extend prior slot0 ruling without these distinct sense witnesses.',[CW,'https://www.collinsdictionary.com/us/dictionary/english/cellar','https://cluboenologique.com/story/steven-spurrier-what-im-drinking-in-lockdown/']),
 (90681,2):('American Heritage explicitly lists the sports ranking slang in this physical basement head, with example from last in pennant standings. Native exact scope shares article etymology celer < cellarium < cella; no salt-root candidate.',[CW,'https://www.collinsdictionary.com/us/dictionary/english/cellar']),
 (90681,3):('Original Historic England research pairs the form history cellarium with modern subterranean space/basement sense. AHD and native archived head independently match. This scope is not salt-vessel and no substantive index data altered.',[CW,'https://historicengland.org.uk/research/results/reports/8876/TheUndercroftsofWestgateStreetGloucesterHistoricBuildingsAssessment#page=14']),
}
H={
 (61481,0):('AHD establishes nautical companionway exact and traces nautical companion probably through Dutch kompanje, OF compagne, Italian pantry, and reconstructed Late Latin compānia (food eaten with bread). Relationship to panis therefore possible, but exact existing PAN companio person-noun carrier is not documented through this alternate route. No canonical wrong-root conclusion and no model alias.', ['https://ahdictionary.com/word/search.html?q=companionways','https://www.pbo.co.uk/nautical-almanac/glossary-of-nautical-terms/companionway-6995']),
 (41754,0):('Primary Finnish grammar affirms exact nominal instructive case; Estonian literature contests a corresponding independent category, and published comparative paper clearly marks instructive Finnish vs terminative Estonian. Specialist source traces term to instructus plus -ive (not instruction noun); active STRUCT models have direction-in and instructio but no instructivus morphological partner. No exact Finnish+Estonian whole scope closure.', ['https://jkorpela.fi/finnish/term_table.html','https://jkorpela.fi/finnish/Instructive.html','https://www.cambridge.org/core/journals/nordic-journal-of-linguistics/article/perceived-similarity-between-written-estonian-and-finnish-strings-of-letters-or-morphological-units/34E4FA44EBC2DECCA74AB96AD3B43ED1']),
 (322321,0):('Bouvier and Webster establish act of holding and identify a writ granting the right separately. Bouvier expressly notes detainer may be unlawful in some circumstances. Frozen first archived gloss fuses right and actual custody; meaning is not proven in that full conflated scope. Existing agent account in separate #322322 stays unchanged. Native Anglo-Norman historical route not identical to agent suffix.', ['https://openjurist.org/law-dictionary/bouvier-1839/detainer','https://1828.mshaffer.com/d/word/detainer','https://www.anglo-norman.net/entry/detenir']),
 (91585,0):('Exact spatial sense exists for the source verb, and ordinary participial tokens permit it. Cambridge separately labels only the calm composure reading as lexical adjective. No enough independent evidence for a distinct lexical space-restricted adjective separate from ordinary participle; do not transfer the current verb F or invent new model.', ['https://dictionary.cambridge.org/dictionary/english/contained','https://www.ahdictionary.com/word/search.html?q=contain']),
}
T='stage643_v181_reconciled_census'; V='stage643_v302_effective_scope_formation'; Q='stage643_current_recorded_pool'
out=[];hold=[];alias=[];wrong=[];wanted=set(S)|set(H)|set(X)|set(A)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:'+suffix) for suffix in ('struct','loc','sal','ten','pan')]:continue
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
  if t in X:
   msg,urls=X[t]
   s0,r0=q.execute('select exact_whole_slot_status,original_slot from '+V+' where census_id=? and source_slot=0',(cid,)).fetchone()
   assert s0=='prior_exact_scope_hold' and json.loads(r0)['source']==exact(90681,0)
   separate=[(json.loads(w)['source'],e,m) for w,e,m in q.execute('select original_slot,exact_whole_slot_status,exact_whole_slot_model from '+V+' where census_id=?',(cid,)) if json.loads(w)['source']==exact(90683,0)]
   assert separate==[(exact(90683,0),'documented_formation_admission_separate','stage643:model:sal:en:latin-pivot:salarius')]
   pr,=z['all_prior_source_roles'];_,ph=payload(pr['table'],'model=? and reference=? and reading=?',(pr['model'],ref,pr['key']))
   assert ph==pr['sha256'] and pr['key']!=ss['id']
   wrong.append(dict(d0,analysis=msg,publisher_links=urls,prior_slot0_SHA=ph,disposition='documented_wrong_family_exact_source_scope',no_whole_head_rejection=True,exact_formation_model=None,unchanged_salt_holder_scope=separate[0]))
   continue
  cm,ix,donors,an,urls=(A if t in A else S)[t]
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(Q,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  (alias if t in A else out).append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='orthographic_variant_of_existing_lexeme_no_new_derivative' if t in A else 'documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(wrong),len(alias),len(hold))==(1,3,1,4),wanted
print(json.dumps(dict(reference_logical_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V,formation_only_rows=out,wrong_model_scope_evidence=wrong,orthographic_alias_evidence=alias,untouched_prior_or_bounded=hold,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
