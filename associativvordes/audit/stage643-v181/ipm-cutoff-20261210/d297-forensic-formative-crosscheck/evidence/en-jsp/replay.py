"""Immutable exact JAC/SALV/PON source joins, never admission or rank decisions."""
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
assert sha(np)=='41ad39413101d6c4eeef7fe54c72c2e9b9fc3922c99b56b22b58dee2d3aeb127'
n=json.loads(np.read_bytes());a=n['articles'];src=n['source_sha256']
def exact(line,k):
 r=a[str(line)];s=r['senses'][k];return [src,line,k,r['source_sha256'],s.get('id')]
J='jac:en:latin-pivot:subjectus'
P='pon:en:prefix:out:ex'
L='salv:en:latin-pivot:salvo'
AHD='https://www.ahdictionary.com/word/search.html?q=salve'
ANO='https://anglo-norman.net/entry/salver_1'
CO='https://www.collinsdictionary.com/english-language-learning/underexpose'
VEL='https://web-archive.southampton.ac.uk/cogprints.org/6451/1/Velmans_epistemology_chapter_for_Blackwell.pdf#page=8'
S={
 (169089,0):(J,5590,[(9749,1),(9749,2)],'Native inter- + subjective. Episteme primary work gives interacting subject standpoints in a shared belief model, not mere private feeling of canonical subjective #9749:0. English donor independently Latin subiectivus, same subjectus owner branch rather than objectum or programme subject. Narrow interaction meaning kept distinct from shareable verification subreading.', ['https://www.cambridge.org/core/journals/episteme/article/abs/intersubjective-belief/4CC365F64E58E4B1EF4D46F33367FFC3',VEL]),
 (169089,1):(J,5590,[(9749,2),(9749,6)],'Exact accessibility across subjects contrasted with the single-person unverifiability of subjective #9749:6. Max Velmans original chapter explicitly explains transition to intersubjective agreement between separate observers. Native modifier inter- + subjective with prior Latin subiectivus unchanged; not evidence that subjective and intersubjective are synonyms.', [VEL]),
 (158840,0):(L,10182,[(54585,3),(91949,0),(91948,0),(91948,4)],'Nautical action noun salve to save + -er. Collins explicitly recognizes same-spelling salver as salvor in rescue of ship or cargo. AHD documents nautical verb as separate salve² backformed from salvage or salvable, not Germanic healing verb. Anglo-Norman historical source attests French salver exactly in shipwreck salvage; same Latin salvo branch. Frozen mixed donor article #54585:3 is referenced solely as the conflicting whole-article annotation, never copied with its Germanic etymology. It is not the meal-serving salver #158841:0 or Germanic healer/quack #158839:0/1. No guarantee that the one exact article covers all possible salver meanings.', [AHD,ANO,'https://www.collinsdictionary.com/dictionary/english/salvor','https://vidyaprasar.dei.ac.in/wp-content/uploads/2022/03/Unit-II-.pdf#page=18']),
 (223805,0):(P,9137,[(12662,1)],'Native under- + expose and Collins exact photo verb. Active French expose from Latin exponō as same inherited verb branch; prior canonical disclose gloss is not transferred. Formation is neither noun exposure nor exposition/expositio, and separate frozen adjective line223806 is outside this exact census.', [CO,'https://www.merriam-webster.com/dictionary/underexpose']),
 (223805,1):(P,9137,[(12662,0)],'Native under- + expose with independent exact Collins fail-to-subject-to-expected-publicity sense. Same expose verb carrier, no claim of identity to photo-exposure or calculation based on earlier broad canonical reveal gloss.', [CO])
}
W='https://www.gutenberg.org/cache/epub/668/pg668-images.html'
AHS='https://www.ahdictionary.com/word/search.html?q=sally'
N={
 (158839,0):(L,'Germanic sealfian / salve as a remedy, as Webster original and AHD explicitly distinguish; not the historical Romance saving verb or separately documented agent #158840.',[(54585,1),(54584,0)],[W,AHD]),
 (158839,1):(L,'Original Webster records the negative derivative medical fraud/quacksalver directly under salve as a remedy. Neither root ancestry nor meaning is the cargo-rescue branch. No inference to independently spelled salvor.',[(54585,1),(158839,0)],[W,AHD]),
 (31012,0):(L,'Old English sealh willow exact source branch (native); original 1839 Herefordshire glossary explicitly equates sally with willow and Suffolk sallow. Not from Latin salvo, no cross-scope alias.',[(31012,0)],['https://gredos.usal.es/bitstream/10366/144487/2/SC_G_C_Lewis_Glossary_of_Provincial_Words_Used_in_Herefordshire_1839.pdf#page=66','https://upload.wikimedia.org/wikipedia/commons/a/a0/A_New_Glossary_of_the_Dialect_of_the_Huddersfield_District_%281928%29.pdf#page=122']),
}
for j,desc in enumerate(('sortie','sudden rush','quip','jaunt')):
 N[31013,j]=(L,'Original AHD labels exact '+desc+' as a noun sense of French saillie from Latin salīre leap, not salvo. Grouped native historical branch does not carry over to the uncertain bell-rope slot4. No bare-rank exclusion.',[(31013,j)],[AHS])
H={
 (31012,1):'Australian botanical primary literature supports explicit tree compounds White Sally, not the exact standalone candidate any willow-like tree; underlying affinity alone is not exact scope.',
 (31012,2):'Known willow wood and compounds do not independently establish a standalone name for an object manufactured from willow. No exact recovery.',
 (93942,0):'Native exposition + -al and Collins noun subordinate adjective support explanatory/characterized-by-exposition. Archived passive explained-in-clear-terms not independently proven identically; preserve separate exact reading and candidate.',
 (275031,0):'Semantics expository attested; English reported exposit(ion) + -ive in native lexicon, but Latin expositivus independently exists in Corpus Thomisticum and an early English borrowing cannot be ruled out based on spelling. Distinct from active expositio unless historical route established.'
}
T='stage643_v181_reconciled_census'
K='stage643_current_recorded_pool'
V295='stage643_v296_effective_scope_formation'
out=[];neg=[];hold=[];wanted=set(S)|set(N)|set(H)
for cid,r in q.execute("select id,payload from "+T):
 z=json.loads(r)
 if (z.get('language'),z.get('family')) not in [('en','et11:family:jac'),('en','et11:family:salv'),('en','et11:family:pon')]:continue
 for j,st in enumerate(z['slots']):
  l,i=st['source'][1:3];t=l,i
  if t not in wanted:continue
  wanted.remove(t)
  rr=a[str(l)];ss=rr['senses'][i];ref=rr['word']+'\t'+rr['pos']
  assert exact(l,i)==st['source'] and ss['glosses']==st['glosses'] and ref==z['reference']
  assert st['status']=='undecided' and not st['holds'] and not st.get('model')
  ev,=q.execute('select exact_whole_slot_model,exact_whole_slot_status,development_overlay from '+V295+' where census_id=? and source_slot=?',(cid,j)).fetchall()
  assert ev==(None,'undecided',None),(t,ev)
  d0=dict(census_id=cid,census_sha256=h(r),source_slot=j,source_tuple=st['source'],reference=ref,source_pos=rr['pos'],glosses=ss['glosses'],source_status_before=st['status'],native_formation=rr['etymology'],source_scope=':'.join(str(x) for x in st['source'][:4]),provenance_exact_scope_only=True,not_membership_admission=True,old_comparators_untouched=True,prior_source_roles=z['all_prior_source_roles'])
  if t in H:
   hold.append(dict(d0,blocker=H[t]));continue
  if t in N:
   cm,an,guards,us=N[t]
   neg.append(dict(d0,documented_not_target_model='stage643:model:'+cm,documented_scope_only=True,no_bare_ref_pruning=True,exact_contrast_readings=[exact(x,y) for x,y in guards],analysis=an,publisher_links=us));continue
  cm,ix,donors,an,urls=S[t];cm='stage643:model:'+cm
  sk=f'et11:membership:{ix}';sr,sh=payload('membership','id=?',(sk,))
  assert sr['documented_model']==cm and q.execute('select model_id from binding where membership_id=?',(sk,)).fetchone()==(cm,)
  _,mh=payload('model','id=?',(cm,))
  refs={}
  for k in ('stage643_model_rank','stage643_working_rank'):
   kr,kh=payload(K,'rank_table=? and model=?',(k,cm))
   refs[k]={'pool_SHA':kh,'current_same_spelling_edges':[x for x in kr['recorded_competitors'] if x[1] and x[1].split('\t')[0].casefold()==rr['word'].casefold()],'global_certified':kr['global_certified']}
  out.append(dict(d0,active_model_checked=cm,active_model_anchor={'scope':sk,'sense':sr['sense'],'gloss':sr['gloss'],'membership_SHA':sh,'model_SHA':mh,'model':cm,'first_formative':sr.get('documented_first_component')},current_rank_receipts=refs,exact_donor_readings=[exact(x,y) for x,y in donors],analysis=an,publisher_links=urls,formation_route_status='documented_formation_admission_separate',exact_formation_model=cm))
assert not wanted and (len(out),len(neg),len(hold))==(5,7,4)
# Verify nonaffected prior held aliases and old optical projectionist remain intact without reopening.
same={}
for ref,j,expected in [('salver\tnoun',3,'documented_formation_admission_separate'),('sally\tnoun',8,'prior_exact_scope_hold'),('projectionist\tnoun',0,'documented_formation_admission_separate')]:
 ((model,status,scope),)=q.execute("select exact_whole_slot_model,exact_whole_slot_status,original_slot from "+V295+" where reference=? and source_slot=?",(ref,j)).fetchall()
 assert status==expected
 same[ref]=[j,model,status,h(scope)]
print(json.dumps(dict(reference_SQLite_SHA=pin,frozen_native_subset_SHA=sha(np),effective_scope_view=V295,formation_only_rows=out,wrong_model_scope_evidence=neg,unresolved_or_bounded=hold,selected_untouched_aliases=same,membership_changes=0,rank_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
